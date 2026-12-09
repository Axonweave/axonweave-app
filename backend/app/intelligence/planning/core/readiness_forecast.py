"""Forecast how ready a learner will be on exam day, as a range, and set a daily target.

Two numbers bracket the forecast:
 - low: share of topics still remembered well on exam day if no more study happens;
 - high: that share plus the topics the learner could still fix at a steady pace before the exam.
Topics never practised count as not ready. The forecast is a range on purpose: it is a prediction
from a few signals, not a promise. Pure standard library; "today" is passed in."""

from __future__ import annotations

import math
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True)
class Params:
    ready_recall: float = 0.7  # predicted recall at or above this counts as ready
    minutes_per_topic: float = 10.0  # study time to fix one topic
    max_topics_per_day: float = 3.0  # the most a learner is asked to take on per day
    pace_efficiency: float = 0.7  # share of the planned topics assumed to stick (for the high end)


@dataclass(frozen=True)
class Forecast:
    days_left: int
    topics: int
    practised: int
    ready_low: float  # 0..1, no more study
    ready_high: float  # 0..1, studying at the target pace
    topics_to_fix: int  # topics not ready on exam day without study
    target_topics_per_day: int
    target_minutes_per_day: int
    feasible: bool  # the target fits within max_topics_per_day


def forecast(
    total_topics: int,
    recall_on_exam_day: Mapping[str, float],
    exam: date,
    today: date,
    params: Params | None = None,
) -> Forecast | None:
    """`recall_on_exam_day` holds the predicted recall of each PRACTISED topic on exam day with no
    more study. None when the exam is not in the future or the subject has no topics."""
    p = params or Params()
    days = (exam - today).days
    if days < 1 or total_topics < 1:
        return None
    ready_now = sum(1 for r in recall_on_exam_day.values() if r >= p.ready_recall)
    fix = total_topics - ready_now  # includes topics never practised
    per_day = math.ceil(fix / days) if fix else 0
    feasible = per_day <= p.max_topics_per_day
    capacity = p.max_topics_per_day * days
    fixed = min(fix, capacity) * p.pace_efficiency
    low = ready_now / total_topics
    high = min(1.0, (ready_now + fixed) / total_topics)
    shown = int(min(per_day, math.ceil(p.max_topics_per_day)))
    return Forecast(
        days_left=days,
        topics=total_topics,
        practised=len(recall_on_exam_day),
        ready_low=round(low, 3),
        ready_high=round(high, 3),
        topics_to_fix=fix,
        target_topics_per_day=shown,
        target_minutes_per_day=round(shown * p.minutes_per_topic),
        feasible=feasible,
    )
