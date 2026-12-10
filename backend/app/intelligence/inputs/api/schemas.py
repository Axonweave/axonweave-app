"""Response shapes of the inputs module."""

from pydantic import BaseModel


class InputsAvailabilityOut(BaseModel):
    available: bool
    reason: str | None  # why it is not available, in words for the learner


class InputsAvailabilityResponse(BaseModel):
    success: bool = True
    data: InputsAvailabilityOut
