"""Shapes of the trust endpoints (names prefixed `Trust`)."""

import datetime as dt

from pydantic import BaseModel, ConfigDict, Field

from app.intelligence.shared.schemas import DeletedOut


class TrustSignalOut(BaseModel):
    key: str
    description: str
    on: bool
    recorded: int


class TrustPrivacyOut(BaseModel):
    tracking_enabled: bool
    total_recorded: int
    signals: list[TrustSignalOut]


class TrustPrivacyResponse(BaseModel):
    success: bool = True
    data: TrustPrivacyOut


class TrustSignalSwitchIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    on: bool


class TrustDeleteResponse(BaseModel):
    success: bool = True
    data: DeletedOut


class TrustExperimentFeatureOut(BaseModel):
    key: str
    label: str


class TrustExperimentRunningOut(BaseModel):
    feature: str
    label: str
    day: int
    days: int


class TrustExperimentResultOut(BaseModel):
    feature: str
    label: str
    stopped_early: bool
    verdict: str  # "insufficient", "better_without", "worse_without" or "no_clear_difference"
    baseline_accuracy: float | None
    trial_accuracy: float | None
    difference: float | None
    low: float | None  # lower end of the 95% interval for the difference
    high: float | None
    baseline_answers: int
    trial_answers: int
    note: str  # what the data does and does not show


class TrustExperimentOut(BaseModel):
    features: list[TrustExperimentFeatureOut]  # what can be tried now
    running: TrustExperimentRunningOut | None
    result: TrustExperimentResultOut | None


class TrustExperimentResponse(BaseModel):
    success: bool = True
    data: TrustExperimentOut


class TrustExperimentStartIn(BaseModel):
    feature: str = Field(min_length=1, max_length=32)
    consent: bool  # the learner agrees to compare their own recall in the two weeks


class TrustLocalDayOut(BaseModel):
    day: dt.date
    events: int


class TrustLocalProfileOut(BaseModel):
    enabled: bool
    days: list[TrustLocalDayOut]  # the counts this device has sent


class TrustLocalProfileResponse(BaseModel):
    success: bool = True
    data: TrustLocalProfileOut


class TrustLocalSwitchIn(BaseModel):
    enabled: bool


class TrustLocalDayIn(BaseModel):
    day: dt.date
    events: int = Field(ge=0, le=5000)


class TrustLocalDaysIn(BaseModel):
    days: list[TrustLocalDayIn] = Field(max_length=60)
