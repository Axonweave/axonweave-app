"""Local-first profile: what the server accepts from the learner's device. Pure.

The browser builds the profile from study marks that never leave the device and sends one small row
per day: a count. This validates those rows (nothing else is accepted), so a client cannot smuggle
text, ids or a long history through the endpoint."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, timedelta


@dataclass(frozen=True)
class Params:
    max_days_per_request: int = 60
    history_days: int = 400  # older days are refused
    max_events: int = 5000  # in one day


@dataclass(frozen=True)
class Day:
    day: date
    events: int


def clean(
    rows: Sequence[tuple[date, int]], today: date, params: Params | None = None
) -> list[Day] | None:
    """The valid days, one row per date (the last one wins), or None if any row is invalid."""
    p = params or Params()
    if len(rows) > p.max_days_per_request:
        return None
    by_day: dict[date, Day] = {}
    for d, events in rows:
        if (
            d > today
            or d < today - timedelta(days=p.history_days)
            or not 0 <= events <= p.max_events
        ):
            return None
        by_day[d] = Day(d, events)
    return sorted(by_day.values(), key=lambda x: x.day)
