"""Shapes of the learner_model endpoints (names prefixed `LearnerModel`)."""

from __future__ import annotations

import uuid
from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

Goal = Literal["exam", "mastery", "catch_up", "curiosity"]


class LearnerModelExamOut(BaseModel):
    subject_id: uuid.UUID
    subject_name: str
    exam_date: date
    days_left: int


class LearnerModelOnboardingOut(BaseModel):
    answered: bool  # the learner has answered or skipped at least once
    skipped: bool
    goal: Goal | None
    preferred_start_hour: int | None
    preferred_end_hour: int | None
    exams: list[LearnerModelExamOut]


class LearnerModelOnboardingResponse(BaseModel):
    success: bool = True
    data: LearnerModelOnboardingOut


class LearnerModelOnboardingIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    goal: Goal | None = None
    preferred_start_hour: int | None = Field(default=None, ge=0, le=23)
    preferred_end_hour: int | None = Field(default=None, ge=0, le=23)


class LearnerModelExamIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    exam_date: date | None = None  # null removes the exam date


class LearnerModelCalibrationOut(BaseModel):
    answers: int
    brier: float | None
    sure_wrong_rate: float | None
    unsure_right_rate: float | None
    overconfident: bool
    underconfident: bool
    fewer_direct_answers: bool
    basis: str  # "history" or "too_little_data"


class LearnerModelCalibrationResponse(BaseModel):
    success: bool = True
    data: LearnerModelCalibrationOut


class LearnerModelStrengthOut(BaseModel):
    concept_id: str
    name: str
    answers: int  # unsure or guess answers
    correct: int


class LearnerModelStrengthsResponse(BaseModel):
    success: bool = True
    data: list[LearnerModelStrengthOut]


class LearnerModelMemoryOut(BaseModel):
    concept_id: str
    name: str
    stability_days: float
    recall: float
    cards: int


class LearnerModelMemoryResponse(BaseModel):
    success: bool = True
    data: list[LearnerModelMemoryOut]


class LearnerModelPairOut(BaseModel):
    a_id: str
    a_name: str
    b_id: str
    b_name: str
    similarity: float
    together: int  # times errors on both fell close together


class LearnerModelPairsResponse(BaseModel):
    success: bool = True
    data: list[LearnerModelPairOut]


class LearnerModelClusterConceptOut(BaseModel):
    id: str
    name: str


class LearnerModelClusterOut(BaseModel):
    key: str
    concepts: list[LearnerModelClusterConceptOut]
    label: str | None  # null until a model has named the group
    example: str | None


class LearnerModelClustersResponse(BaseModel):
    success: bool = True
    data: list[LearnerModelClusterOut]


class LearnerModelInsightOut(BaseModel):
    key: str
    text: str
    evidence: str
    why: str | None


class LearnerModelInsightsResponse(BaseModel):
    success: bool = True
    data: list[LearnerModelInsightOut]


class LearnerModelEnergyIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    level: int = Field(ge=1, le=5)


class LearnerModelEnergyOut(BaseModel):
    level: int | None  # today's tap, or null when there is none
    minutes_factor: float  # multiply a planned session length by this
    ease: bool  # go easier today


class LearnerModelEnergyResponse(BaseModel):
    success: bool = True
    data: LearnerModelEnergyOut
