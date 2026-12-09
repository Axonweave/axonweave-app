"""Shapes of the practice endpoints (names prefixed `Practice`)."""

from pydantic import BaseModel


class PracticeTimingOut(BaseModel):
    default_retention: float
    retention: float  # the target the scheduler uses for this learner
    basis: str  # "history" or "default"
    reviews: int  # on-time reviews behind the fit
    observed: float | None  # share of those recalled


class PracticeTimingResponse(BaseModel):
    success: bool = True
    data: PracticeTimingOut
