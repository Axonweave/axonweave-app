"""Points for effort, not for time.

Each recall or answer attempt earns points. Harder material (lower mastery) and spaced attempts
(returning to a concept after a day or more) earn more. Rereading, opening pages and time spent
earn nothing, and a daily cap keeps it from being gamed. Pure standard library."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import date, datetime, timedelta

ATTEMPT_KINDS = frozenset({"answer", "recall"})


@dataclass(frozen=True)
class Params:
    base_points: float = 1.0  # points for any attempt
    hard_bonus: float = 1.0  # extra points at mastery 0 (scales down to 0 at mastery 1)
    spaced_bonus: float = 1.0  # extra points when the concept was last attempted a day or more ago
    spaced_after_hours: int = 20  # hours since the last attempt that count as "spaced"
    repeat_window_seconds: int = 60  # attempts on one concept this close count once
    daily_cap: float = 30.0  # most points one day can earn


@dataclass(frozen=True)
class Attempt:
    kind: str
    at: datetime
    concept_id: str | None = None


@dataclass(frozen=True)
class Rewards:
    today: float
    cap: float
    capped: bool  # today's cap has been reached
    week: float  # last seven days, each day capped
    spaced_today: int  # today's attempts that earned the spaced bonus


def _local_day(at: datetime, offset_minutes: int) -> date:
    return (at + timedelta(minutes=offset_minutes)).date()


def score(
    attempts: Sequence[Attempt],
    mastery: Mapping[str, float],
    today: date,
    offset_minutes: int = 0,
    params: Params | None = None,
) -> Rewards:
    p = params or Params()
    last_seen: dict[str, datetime] = {}
    per_day: dict[date, float] = defaultdict(float)
    spaced_today = 0
    for a in sorted((a for a in attempts if a.kind in ATTEMPT_KINDS), key=lambda a: a.at):
        prev = last_seen.get(a.concept_id) if a.concept_id else None
        if a.concept_id:
            last_seen[a.concept_id] = a.at
        if prev is not None and (a.at - prev).total_seconds() < p.repeat_window_seconds:
            continue  # a double tap is one attempt
        points = p.base_points
        if a.concept_id and a.concept_id in mastery:
            points += p.hard_bonus * (1.0 - max(0.0, min(1.0, mastery[a.concept_id])))
        spaced = prev is not None and (a.at - prev) >= timedelta(hours=p.spaced_after_hours)
        if spaced:
            points += p.spaced_bonus
        day = _local_day(a.at, offset_minutes)
        per_day[day] += points
        if spaced and day == today:
            spaced_today += 1
    capped_days = {d: min(v, p.daily_cap) for d, v in per_day.items()}
    week = sum(v for d, v in capped_days.items() if 0 <= (today - d).days < 7)
    day_total = capped_days.get(today, 0.0)
    return Rewards(
        day_total, p.daily_cap, per_day.get(today, 0.0) >= p.daily_cap, week, spaced_today
    )
