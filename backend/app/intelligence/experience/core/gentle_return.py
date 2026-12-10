"""After days away: a short, easy restart instead of a wall of overdue cards. Pure.

When the learner has been away a few days and many cards are overdue, pick the few worth saving
first (still recoverable, closest to being forgotten) and spread the rest over the coming days.
Nothing about the schedule changes; this only suggests where to begin."""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass


@dataclass(frozen=True)
class Params:
    away_days: int = 3  # days away that call for a gentle return
    overdue_min: int = 15  # overdue cards before it is worth shrinking the queue
    first_batch: int = 10
    recoverable_recall: float = 0.3  # below this a card is mostly lost; relearn it later
    spread_days: int = 5  # days the rest is spread over


@dataclass(frozen=True)
class Candidate:
    card_id: str
    recall: float | None


@dataclass(frozen=True)
class Restart:
    first: tuple[str, ...]  # card ids worth saving first
    remaining: int
    per_day: int  # suggested cards a day for the rest


def applies(days_away: int | None, overdue: int, params: Params | None = None) -> bool:
    p = params or Params()
    return days_away is not None and days_away >= p.away_days and overdue >= p.overdue_min


def plan(cands: Sequence[Candidate], params: Params | None = None) -> Restart:
    p = params or Params()
    known = [c for c in cands if c.recall is not None]
    recoverable = sorted(
        (c for c in known if (c.recall or 0.0) >= p.recoverable_recall),
        key=lambda c: (c.recall, c.card_id),
    )
    first = [c.card_id for c in recoverable[: p.first_batch]]
    remaining = len(cands) - len(first)
    return Restart(
        tuple(first), remaining, math.ceil(remaining / p.spread_days) if remaining else 0
    )
