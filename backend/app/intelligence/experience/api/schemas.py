"""Shapes of the experience endpoints (names prefixed `Experience`)."""

import uuid

from pydantic import BaseModel


class ExperienceActionOut(BaseModel):
    kind: str  # "due", "weak", "exam", "resume" or "insight"
    title: str
    href: str
    minutes: int
    why: str | None


class ExperienceTodayOut(BaseModel):
    actions: list[ExperienceActionOut]
    exam_days: int | None
    exam_subject: str | None


class ExperienceTodayResponse(BaseModel):
    success: bool = True
    data: ExperienceTodayOut


class ExperienceWelcomeOut(BaseModel):
    message: str | None  # None when there is nothing worth saying
    href: str | None


class ExperienceWelcomeResponse(BaseModel):
    success: bool = True
    data: ExperienceWelcomeOut


class ExperienceStepOut(BaseModel):
    kind: str  # "warmup", "practice", "new" or "wrapup"
    title: str
    minutes: int
    href: str


class ExperienceSessionOut(BaseModel):
    minutes: int  # the planned total (energy can shorten what was asked for)
    asked: int
    steps: list[ExperienceStepOut]


class ExperienceSessionResponse(BaseModel):
    success: bool = True
    data: ExperienceSessionOut


class ExperienceWarmupCardOut(BaseModel):
    id: uuid.UUID
    front: str
    back: str


class ExperienceWarmupOut(BaseModel):
    cards: list[ExperienceWarmupCardOut]


class ExperienceWarmupResponse(BaseModel):
    success: bool = True
    data: ExperienceWarmupOut


class ExperienceSummaryOut(BaseModel):
    answered: int
    correct: int
    doubts: int
    minutes: int
    strongest: str | None  # a concept answered correctly several times in a row
    strongest_streak: int


class ExperienceNextOut(BaseModel):
    title: str
    href: str
    minutes: int


class ExperienceWrapupOut(BaseModel):
    summary: ExperienceSummaryOut | None  # None when the session was too short to summarise
    next: ExperienceNextOut | None


class ExperienceWrapupResponse(BaseModel):
    success: bool = True
    data: ExperienceWrapupOut


class ExperienceWinOut(BaseModel):
    message: str | None  # None when nothing new happened or one was already shown today
    kind: str | None  # "strong" or "recovered"


class ExperienceWinResponse(BaseModel):
    success: bool = True
    data: ExperienceWinOut


class ExperienceReturnOut(BaseModel):
    applies: bool  # True after a few days away with many overdue cards
    days_away: int | None
    overdue: int
    cards: list[ExperienceWarmupCardOut]  # the few worth saving first
    remaining: int  # the rest, to be spread over the next days
    per_day: int


class ExperienceReturnResponse(BaseModel):
    success: bool = True
    data: ExperienceReturnOut


class ExperienceReportOut(BaseModel):
    answers: int
    accuracy: float | None
    prev_answers: int
    prev_accuracy: float | None
    days_active: int
    best_hours: list[int]  # local hours of the day when most answers happened
    strongest: list[str]
    weakest: list[str]
    changes: list[str]
    suggestion: str


class ExperienceReportResponse(BaseModel):
    success: bool = True
    data: ExperienceReportOut
