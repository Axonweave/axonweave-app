"""Exam-week mode: shift to compact revision when an exam is close or behaviour changes near it.

Inputs are study minutes per day for the last weeks (from the learner's own sessions), the nearest
exam date and today. Change detection compares the last few days with the learner's own earlier
baseline; nothing here compares learners. Calm wording, no pressure. Standard library only."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date, timedelta
from statistics import mean


@dataclass(frozen=True)
class Params:
    exam_week_days: int = 7  # an exam this close starts exam-week mode
    approach_days: int = 14  # within this, a change in behaviour also starts it
    recent_days: int = 3  # days compared with the baseline
    baseline_days: int = 14  # days of earlier activity that form the baseline
    min_baseline_days: int = 5  # active days needed in the baseline to trust it
    change_ratio: float = 1.5  # recent daily minutes this many times the baseline = a change
    min_minutes: int = 20
    max_minutes: int = 90
    default_minutes: int = 30


@dataclass(frozen=True)
class ExamWeek:
    active: bool
    reason: str  # "exam_week", "behaviour_change" or "none"
    days_left: int | None
    suggested_minutes: int
    message: str


def assess(
    minutes_by_day: Mapping[date, float],
    exam: date | None,
    today: date,
    params: Params | None = None,
) -> ExamWeek:
    p = params or Params()
    if exam is None or exam < today:
        return ExamWeek(False, "none", None, p.default_minutes, "")
    days_left = (exam - today).days
    recent = [minutes_by_day.get(today - timedelta(days=i), 0.0) for i in range(p.recent_days)]
    base_days = [today - timedelta(days=p.recent_days + i) for i in range(p.baseline_days)]
    base = [minutes_by_day[d] for d in base_days if minutes_by_day.get(d, 0.0) > 0]
    baseline = mean(base) if len(base) >= p.min_baseline_days else None
    typical = baseline if baseline else p.default_minutes
    suggested = int(max(p.min_minutes, min(p.max_minutes, round(typical * 1.2))))
    changed = bool(baseline) and mean(recent) >= p.change_ratio * float(baseline or 0)
    if days_left <= p.exam_week_days:
        return ExamWeek(
            True,
            "exam_week",
            days_left,
            suggested,
            "Exam week. A short, focused revision each day is enough; rest counts too.",
        )
    if days_left <= p.approach_days and changed:
        return ExamWeek(
            True,
            "behaviour_change",
            days_left,
            suggested,
            "You are studying more as the exam nears. A compact plan can keep it calm.",
        )
    return ExamWeek(False, "none", days_left, suggested, "")
