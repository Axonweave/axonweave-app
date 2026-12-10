"""Shapes of the planning endpoints (names prefixed `Planning`)."""

import uuid
from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field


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


class PlanningExamWeekOut(BaseModel):
    active: bool
    reason: str  # "exam_week", "behaviour_change" or "none"
    days_left: int | None
    suggested_minutes: int  # a compact daily revision length, from the learner's own habit
    message: str
    subject_id: uuid.UUID | None
    subject: str | None


class PlanningExamWeekResponse(BaseModel):
    success: bool = True
    data: PlanningExamWeekOut


class PlanningSliceOut(BaseModel):
    subject_id: uuid.UUID
    subject: str
    minutes: int
    topics: int  # topics this time can cover
    days_left: int


class PlanningWeekOut(BaseModel):
    week_minutes: int
    planned_minutes: int
    items: list[PlanningSliceOut]


class PlanningWeekResponse(BaseModel):
    success: bool = True
    data: PlanningWeekOut


class PlanningCalendarIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    ics: str = Field(min_length=20, max_length=300_000)


class PlanningCalendarOut(BaseModel):
    blocks: int
    ignored_recurring: int  # repeating events are not expanded
    ignored_all_day: int


class PlanningCalendarResponse(BaseModel):
    success: bool = True
    data: PlanningCalendarOut


class PlanningSlotOut(BaseModel):
    starts_at: datetime
    ends_at: datetime
    fit: float  # 0..1: how much of it is in your usual study time


class PlanningSlotsOut(BaseModel):
    has_calendar: bool
    slots: list[PlanningSlotOut]


class PlanningSlotsResponse(BaseModel):
    success: bool = True
    data: PlanningSlotsOut
