"""Shapes of the trust endpoints (names prefixed `Trust`)."""

from pydantic import BaseModel, ConfigDict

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
