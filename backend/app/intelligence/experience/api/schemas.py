"""Shapes of the experience endpoints (names prefixed `Experience`)."""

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
