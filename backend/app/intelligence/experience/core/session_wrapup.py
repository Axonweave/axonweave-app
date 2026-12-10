"""Summarise the most recent study session from the learner's own events. Pure standard library.

A session is the run of events since the last `session_start` (or the last few hours when there is
none). The summary says what was done and the strongest moment: the concept with the most correct
answers in a row. Counts and ids only; no text."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta


@dataclass(frozen=True)
class Params:
    fallback_hours: int = 3  # window when no session_start is known
    min_answers: int = 3  # answers needed before a wrap-up is worth showing
    min_streak: int = 2  # correct in a row that counts as a strong moment


@dataclass(frozen=True)
class Ev:
    kind: str
    at: datetime
    correct: bool | None = None
    concept_id: str | None = None
    seconds: int | None = None


@dataclass(frozen=True)
class Wrapup:
    answered: int
    correct: int
    doubts: int
    minutes: int
    strongest_concept: str | None
    strongest_streak: int


def summarise(events: Sequence[Ev], now: datetime, params: Params | None = None) -> Wrapup | None:
    p = params or Params()
    ordered = sorted(events, key=lambda e: e.at)
    starts = [e.at for e in ordered if e.kind == "session_start" and e.at <= now]
    since = starts[-1] if starts else now - timedelta(hours=p.fallback_hours)
    mine = [e for e in ordered if since <= e.at <= now]
    answers = [e for e in mine if e.kind in ("answer", "recall") and e.correct is not None]
    if len(answers) < p.min_answers:
        return None
    streaks: dict[str, int] = defaultdict(int)
    run: dict[str, int] = defaultdict(int)
    for e in answers:
        if e.concept_id is None:
            continue
        run[e.concept_id] = run[e.concept_id] + 1 if e.correct else 0
        streaks[e.concept_id] = max(streaks[e.concept_id], run[e.concept_id])
    best = max(streaks.items(), key=lambda kv: (kv[1], kv[0]), default=None)
    first, last = mine[0].at, mine[-1].at
    minutes = max(1, round((last - first).total_seconds() / 60))
    return Wrapup(
        answered=len(answers),
        correct=sum(1 for e in answers if e.correct),
        doubts=sum(1 for e in mine if e.kind == "doubt"),
        minutes=minutes,
        strongest_concept=best[0] if best and best[1] >= p.min_streak else None,
        strongest_streak=best[1] if best and best[1] >= p.min_streak else 0,
    )
