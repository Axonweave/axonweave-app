"""Optional onboarding answers: a goal, an exam date per subject, a preferred study window.

Pure rules, no database. Skipping is always allowed and nothing here is required."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

GOALS: tuple[str, ...] = ("exam", "mastery", "catch_up", "curiosity")
MAX_EXAM_YEARS = 2  # an exam date further than this is almost certainly a typo


@dataclass(frozen=True)
class Window:
    start_hour: int  # local hour the preferred study time opens (0 to 23)
    end_hour: int  # local hour it closes (0 to 23); may be before start for a night window


def valid_goal(goal: str | None) -> bool:
    return goal is None or goal in GOALS


def valid_hours(start: int | None, end: int | None) -> bool:
    """Both set or both empty, each a local hour."""
    if start is None and end is None:
        return True
    return start is not None and end is not None and 0 <= start <= 23 and 0 <= end <= 23


def valid_exam_date(exam: date, today: date) -> bool:
    return today <= exam <= today.replace(year=today.year + MAX_EXAM_YEARS)


def days_left(exam: date, today: date) -> int:
    return (exam - today).days
