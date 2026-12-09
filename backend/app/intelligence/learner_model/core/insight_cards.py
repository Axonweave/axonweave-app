"""Plain-language notes about the learner's own patterns, each with the evidence behind it.

Rules over the learner's recorded events: which weekday and hour they study most, how often they
ask for hints, and how recall holds up after gaps. A card is made only with enough evidence. Pure
standard library; "now" and the timezone offset are passed in."""

from __future__ import annotations

from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta

WEEKDAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")
STUDY_KINDS = frozenset({"answer", "recall", "session_start"})
ATTEMPT_KINDS = frozenset({"answer", "recall"})


@dataclass(frozen=True)
class Params:
    min_events: int = 20  # study events needed before time-of-week cards appear
    day_share: float = 0.3  # share of events on one weekday that makes it a pattern
    hour_window: int = 2  # width in hours of the "most active" window
    hour_share: float = 0.5  # share of events inside the busiest window that makes it a pattern
    min_answers: int = 15  # answers needed before the hint card appears
    hint_share: float = 0.4  # share of answers with a hint that makes it worth saying
    gap_days: float = 3.0  # a gap this long between attempts at a concept counts as "after a gap"
    min_gap_pairs: int = 6  # attempts after a gap (and after a short break) needed for the gap card
    gap_drop: float = 0.15  # how much lower the right-share after a gap must be
    max_cards: int = 3  # cards shown at once


@dataclass(frozen=True)
class Item:
    kind: str
    at: datetime
    correct: bool | None = None
    concept_id: str | None = None
    hints_used: int = 0


@dataclass(frozen=True)
class Insight:
    key: str  # stable id, used to remember a dismissal
    text: str
    evidence: str  # one plain line: the numbers behind it
    count: int  # events behind the card
    total: int  # events considered


def _local(at: datetime, offset_minutes: int) -> datetime:
    return at + timedelta(minutes=offset_minutes)


def _weekday_card(items: Sequence[Item], offset: int, p: Params) -> Insight | None:
    study = [i for i in items if i.kind in STUDY_KINDS]
    if len(study) < p.min_events:
        return None
    days = Counter(_local(i.at, offset).weekday() for i in study)
    day, n = days.most_common(1)[0]
    if n / len(study) < p.day_share:
        return None
    return Insight(
        f"weekday:{day}",
        f"You do most of your studying on {WEEKDAYS[day]}s.",
        f"{n} of your last {len(study)} study actions were on a {WEEKDAYS[day]}.",
        n,
        len(study),
    )


def _hour_card(items: Sequence[Item], offset: int, p: Params) -> Insight | None:
    study = [i for i in items if i.kind in STUDY_KINDS]
    if len(study) < p.min_events:
        return None
    hours = Counter(_local(i.at, offset).hour for i in study)
    best_start, best = 0, -1
    for start in range(24):
        inside = sum(hours[(start + k) % 24] for k in range(p.hour_window))
        if inside > best:
            best_start, best = start, inside
    if best / len(study) < p.hour_share:
        return None
    end = (best_start + p.hour_window) % 24
    return Insight(
        f"hour:{best_start}",
        f"You study best around {best_start:02d}:00 to {end:02d}:00.",
        f"{best} of your last {len(study)} study actions fell in that window.",
        best,
        len(study),
    )


def _hint_card(items: Sequence[Item], p: Params) -> Insight | None:
    answers = [i for i in items if i.kind == "answer"]
    if len(answers) < p.min_answers:
        return None
    hinted = sum(1 for a in answers if a.hints_used > 0)
    if hinted / len(answers) < p.hint_share:
        return None
    return Insight(
        "hints",
        "You reach for hints often. Trying one more time first may help it stick.",
        f"You used a hint on {hinted} of your last {len(answers)} answers.",
        hinted,
        len(answers),
    )


def _gap_card(items: Sequence[Item], p: Params) -> Insight | None:
    by_concept: dict[str, list[Item]] = {}
    for i in items:
        if i.kind in ATTEMPT_KINDS and i.concept_id and i.correct is not None:
            by_concept.setdefault(i.concept_id, []).append(i)
    after_gap: list[bool] = []
    after_short: list[bool] = []
    for attempts in by_concept.values():
        attempts.sort(key=lambda a: a.at)
        for before, after in zip(attempts, attempts[1:], strict=False):
            days = (after.at - before.at).total_seconds() / 86400
            if not before.correct:
                continue  # only look at things they had right, then asked again
            (after_gap if days >= p.gap_days else after_short).append(bool(after.correct))
    if len(after_gap) < p.min_gap_pairs or len(after_short) < p.min_gap_pairs:
        return None
    gap_rate = sum(after_gap) / len(after_gap)
    short_rate = sum(after_short) / len(after_short)
    if short_rate - gap_rate < p.gap_drop:
        return None
    return Insight(
        "gap",
        "You forget more after a break of a few days. A quick review before a gap helps.",
        f"Right {round(gap_rate * 100)}% of the time after {p.gap_days:g}+ days away, "
        f"{round(short_rate * 100)}% otherwise ({len(after_gap)} and {len(after_short)} answers).",
        len(after_gap),
        len(after_gap) + len(after_short),
    )


def build_insights(
    items: Sequence[Item], offset_minutes: int = 0, params: Params | None = None
) -> list[Insight]:
    """Up to `max_cards` cards, the best-supported first."""
    p = params or Params()
    cards = [
        c
        for c in (
            _weekday_card(items, offset_minutes, p),
            _hour_card(items, offset_minutes, p),
            _hint_card(items, p),
            _gap_card(items, p),
        )
        if c is not None
    ]
    cards.sort(key=lambda c: (-c.count / c.total, c.key))
    return cards[: p.max_cards]
