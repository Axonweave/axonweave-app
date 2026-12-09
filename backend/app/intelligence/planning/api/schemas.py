"""Shapes of the planning endpoints (names prefixed `Planning`)."""

import uuid
from datetime import date

from pydantic import BaseModel


class PlanningForecastOut(BaseModel):
    subject_id: uuid.UUID
    subject: str
    exam_date: date
    days_left: int
    topics: int
    practised: int
    ready_low: float  # share of topics ready on exam day if the learner stops studying
    ready_high: float  # share if they study at the target pace
    topics_to_fix: int
    target_topics_per_day: int
    target_minutes_per_day: int
    feasible: bool  # the target fits within a realistic daily load


class PlanningForecastResponse(BaseModel):
    success: bool = True
    data: list[PlanningForecastOut]
