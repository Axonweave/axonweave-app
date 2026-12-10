"""A calmer streak: missed days shrink the daily goal instead of shaming the learner.

Rules over the days with study activity. Nothing here counts a streak as "lost": a missed day only
makes today's goal smaller, so coming back is easy. Wording is plain and warm, with no pressure.
Pure standard library; today's date is passed in."""

from __future__ import annotations

from collections.abc import Collection
from dataclasses import dataclass
from datetime import date, timedelta


@dataclass(frozen=True)
class Params:
    base_goal: int = 10  # reviews in a normal day's goal
    min_goal: int = 3  # the goal never shrinks below this
    short_gap_days: int = 2  # a gap up to this many days is "a short break"
    short_gap_factor: float = 0.7  # goal multiplier after a short break
    long_gap_factor: float = 0.4  # goal multiplier after a longer break
    rest_window_days: int = 7  # the window in which one rest day is free
    rest_days_free: int = 1  # rest days in that window that never interrupt the rhythm


@dataclass(frozen=True)
class Recovery:
    goal: int  # today's goal, in reviews
    days_since_active: int | None  # None when there is no history
    rhythm_days: int  # consecutive days of activity, allowing the free rest day
    message: str  # plain, warm, no shame and no urgency
    state: str  # "new", "on_track", "short_break" or "long_break"


def _rhythm(active: Collection[date], today: date, p: Params) -> int:
    """Days in a row with activity, ending today or yesterday, allowing free rest days."""
    day = today if today in active else today - timedelta(days=1)
    count = 0
    rest_used: list[date] = []
    while True:
        if day in active:
            count += 1
        else:
            recent = [d for d in rest_used if (day - d).days < p.rest_window_days]
            if len(recent) >= p.rest_days_free or (day - timedelta(days=1)) not in active:
                break
            rest_used.append(day)
        day -= timedelta(days=1)
    return count


def plan(active: Collection[date], today: date, params: Params | None = None) -> Recovery:
    p = params or Params()
    past = [d for d in active if d <= today]
    if not past:
        return Recovery(
            p.base_goal, None, 0, "Whenever you are ready, a few cards is plenty.", "new"
        )
    gap = (today - max(past)).days
    rhythm = _rhythm(set(past), today, p)
    if gap <= 1:
        return Recovery(p.base_goal, gap, rhythm, "You are in a good rhythm.", "on_track")
    factor = p.short_gap_factor if gap <= p.short_gap_days else p.long_gap_factor
    goal = max(p.min_goal, round(p.base_goal * factor))
    state = "short_break" if gap <= p.short_gap_days else "long_break"
    message = (
        f"Welcome back. A smaller goal for today: {goal} cards."
        if state == "short_break"
        else f"Good to see you. Let us start gently with {goal} cards."
    )
    return Recovery(goal, gap, rhythm, message, state)
