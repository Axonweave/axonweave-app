"""A 3-question warm-up from what the learner reviewed in recent sessions. Pure standard library.

Among cards reviewed in the last few days (but not already today, which would not be "last time"),
the ones most likely to be forgotten come first."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta


@dataclass(frozen=True)
class Params:
    size: int = 3
    window_days: int = 3  # how far back "last time" reaches
    unknown_recall: float = 0.5


@dataclass(frozen=True)
class Candidate:
    card_id: str
    recall: float | None
    last_review_at: datetime | None


def pick(
    cands: Sequence[Candidate], now: datetime, today_start: datetime, params: Params | None = None
) -> list[str]:
    p = params or Params()
    since = now - timedelta(days=p.window_days)
    recent = [
        c for c in cands if c.last_review_at is not None and since <= c.last_review_at < today_start
    ]
    ranked = sorted(
        recent, key=lambda c: (p.unknown_recall if c.recall is None else c.recall, c.card_id)
    )
    return [c.card_id for c in ranked[: p.size]]
