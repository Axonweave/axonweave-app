"""Shapes of the social endpoints (names prefixed `Social`)."""

import uuid

from pydantic import BaseModel, ConfigDict, Field


class SocialRoomOut(BaseModel):
    id: uuid.UUID
    name: str
    role: str  # "owner" or "member"
    members: int
    studying_now: int  # a count only: nobody is named
    invite_token: str | None  # shown once, when the room is created


class SocialRoomResponse(BaseModel):
    success: bool = True
    data: SocialRoomOut


class SocialRoomListResponse(BaseModel):
    success: bool = True
    data: list[SocialRoomOut]


class SocialRoomCreateIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str | None = Field(default=None, max_length=120)


class SocialRoomJoinIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    token: str = Field(min_length=10, max_length=200)
