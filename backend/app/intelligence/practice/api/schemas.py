"""Shapes of the practice endpoints (names prefixed `Practice`)."""

import uuid

from pydantic import BaseModel, ConfigDict


class PracticeTimingOut(BaseModel):
    default_retention: float
    retention: float  # the target the scheduler uses for this learner
    basis: str  # "history" or "default"
    reviews: int  # on-time reviews behind the fit
    observed: float | None  # share of those recalled


class PracticeTimingResponse(BaseModel):
    success: bool = True
    data: PracticeTimingOut


class PracticeFadeIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    subject_id: uuid.UUID
    note_id: uuid.UUID


class PracticeSegmentOut(BaseModel):
    text: str
    hidden: bool


class PracticeFadeOut(BaseModel):
    mastery: float | None
    hidden_words: int
    segments: list[PracticeSegmentOut]


class PracticeFadeResponse(BaseModel):
    success: bool = True
    data: PracticeFadeOut
