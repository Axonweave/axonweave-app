"""Brings a card learned late in the evening back after a night's sleep.

A card seen for the first time late in the evening would otherwise come back within minutes. Sleep
helps memory settle, so when it is first learned in the evening (or the small hours) and its first
review would fall before the learner's usual waking hour, the review is moved to that hour. Cards
learned during the day are left alone. Pure standard library; times are UTC, the learner's offset
from UTC is passed in."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta


@dataclass(frozen=True)
class Params:
    evening_hour: int = 20  # learned at or after this local hour counts as evening
    default_wake_hour: int = 8  # local hour the learner usually starts, when nothing says otherwise
    max_wait_hours: int = 16  # never push a review further than this


def sleep_aware_due(
    learned_at: datetime,
    proposed_due: datetime,
    offset_minutes: int,
    wake_hour: int | None = None,
    params: Params | None = None,
) -> datetime:
    """`proposed_due`, or the next waking hour when that is a better first review time."""
    p = params or Params()
    wake = p.default_wake_hour if wake_hour is None else wake_hour
    shift = timedelta(minutes=offset_minutes)
    local = learned_at + shift
    evening = local.hour >= p.evening_hour or local.hour < wake
    next_wake = local.replace(hour=wake, minute=0, second=0, microsecond=0)
    if next_wake <= local:
        next_wake += timedelta(days=1)
    wake_utc = next_wake - shift
    if not evening or proposed_due >= wake_utc:
        return proposed_due
    if wake_utc - learned_at > timedelta(hours=p.max_wait_hours):
        return proposed_due
    return wake_utc
