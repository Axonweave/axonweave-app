"""A weekly summary built from the learner's own numbers. Pure standard library.

Compares this week with the week before for the same learner only. Counts, names and hours; the
one suggestion comes from fixed rules so it can be explained."""

from __future__ import annotations

from collections import Counter
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta


@dataclass(frozen=True)
class Params:
    top: int = 3  # topics listed as strongest and weakest
    min_answers: int = 5  # answers a week needs before accuracy is compared
    drop: float = 0.1  # fall in accuracy worth a mention
    rise: float = 0.1
    best_hours: int = 2


@dataclass(frozen=True)
class Ev:
    kind: str
    at: datetime
    correct: bool | None = None


@dataclass(frozen=True)
class Report:
    answers: int
    accuracy: float | None
    prev_answers: int
    prev_accuracy: float | None
    days_active: int
    best_hours: tuple[int, ...]  # local hours of day, most active first
    strongest: tuple[str, ...]
    weakest: tuple[str, ...]
    changes: tuple[str, ...]
    suggestion: str


def _acc(answers: Sequence[Ev]) -> float | None:
    return round(sum(1 for e in answers if e.correct) / len(answers), 3) if answers else None


def build(
    events: Sequence[Ev],
    now: datetime,
    offset_minutes: int,
    mastery_by_name: Mapping[str, float],
    params: Params | None = None,
) -> Report:
    p = params or Params()
    week = now - timedelta(days=7)
    before = now - timedelta(days=14)
    answers = [e for e in events if e.kind in ("answer", "recall") and e.correct is not None]
    this = [e for e in answers if week < e.at <= now]
    prev = [e for e in answers if before < e.at <= week]
    acc, pacc = _acc(this), _acc(prev)
    days = {(e.at + timedelta(minutes=offset_minutes)).date() for e in this}
    hours = Counter((e.at + timedelta(minutes=offset_minutes)).hour for e in this)
    best = tuple(
        h for h, _ in sorted(hours.items(), key=lambda kv: (-kv[1], kv[0]))[: p.best_hours]
    )
    ranked = sorted(mastery_by_name.items(), key=lambda kv: (kv[1], kv[0]))
    weakest = tuple(n for n, _ in ranked[: p.top])
    strongest = tuple(n for n, _ in reversed(ranked[-p.top :]) if n not in weakest)
    changes: list[str] = []
    if (
        len(this) >= p.min_answers
        and len(prev) >= p.min_answers
        and acc is not None
        and pacc is not None
    ):
        if acc - pacc >= p.rise:
            changes.append("Your accuracy rose compared with the week before.")
        elif pacc - acc >= p.drop:
            changes.append("Your accuracy dipped compared with the week before.")
    if len(this) > len(prev) and prev:
        changes.append("You practised more than the week before.")
    elif len(this) < len(prev) and this:
        changes.append("You practised less than the week before.")
    if not this:
        suggestion = "A few cards today would be a gentle way to start the week."
    elif weakest and (acc is None or acc < 0.7):
        suggestion = f"Spend a little time on {weakest[0]} this week."
    elif len(days) < 3:
        suggestion = "Short sessions on more days beat one long one."
    else:
        suggestion = "Keep the rhythm going and add one new topic."
    return Report(
        len(this),
        acc,
        len(prev),
        pacc,
        len(days),
        best,
        strongest,
        weakest,
        tuple(changes),
        suggestion,
    )
