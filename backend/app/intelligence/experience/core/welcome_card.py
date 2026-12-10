"""Pick the first message when the app opens from the Today ranking and the last session. Pure.

One short, warm line, in a fixed order of priority: greeting (by time away), the top action, the
exam clause when an exam is close. No guilt about time away."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass


@dataclass(frozen=True)
class Params:
    exam_clause_days: int = 30  # mention an exam this close
    away_days: int = 1  # days away before "Welcome back"


@dataclass(frozen=True)
class Welcome:
    message: str
    href: str | None


def build(
    top_titles: Sequence[tuple[str, str]],  # (title, href) of the ranked actions, best first
    exam_days: int | None,
    exam_subject: str | None,
    days_away: int | None,
    params: Params | None = None,
) -> Welcome | None:
    p = params or Params()
    if not top_titles:
        return None
    greeting = "Welcome back." if days_away is not None and days_away >= p.away_days else "Hello."
    parts = [greeting]
    if exam_days is not None and exam_days <= p.exam_clause_days:
        who = f"{exam_subject} exam" if exam_subject else "Exam"
        parts.append(f"Your {who} is in {exam_days} day{'' if exam_days == 1 else 's'}.")
    title, href = top_titles[0]
    parts.append(f"A good place to start: {title}.")
    return Welcome(" ".join(parts), href)
