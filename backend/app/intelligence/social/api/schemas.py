"""Shapes of the social endpoints (names prefixed `Social`)."""

import datetime as dt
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


class SocialChallengeCreateIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    subject_id: uuid.UUID


class SocialScoreOut(BaseModel):
    correct: int
    total: int  # no name: the sender only sees scores


class SocialChallengeOut(BaseModel):
    id: uuid.UUID
    created_at: dt.datetime
    expires_at: dt.datetime
    questions: int
    scores: list[SocialScoreOut]
    token: str | None  # shown once, when the challenge is made


class SocialChallengeResponse(BaseModel):
    success: bool = True
    data: SocialChallengeOut


class SocialChallengeListResponse(BaseModel):
    success: bool = True
    data: list[SocialChallengeOut]


class SocialOptionOut(BaseModel):
    id: str
    text: str


class SocialQuestionOut(BaseModel):
    text: str
    options: list[SocialOptionOut]  # the answer key is not included


class SocialOpenIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    token: str = Field(min_length=10, max_length=200)


class SocialOpenOut(BaseModel):
    id: uuid.UUID
    questions: list[SocialQuestionOut]
    already_answered: bool
    result: SocialScoreOut | None


class SocialOpenResponse(BaseModel):
    success: bool = True
    data: SocialOpenOut


class SocialAnswerIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    answers: list[str | None] = Field(min_length=1, max_length=3)


class SocialAnswerOut(BaseModel):
    correct: int
    total: int
    key: list[str]  # the right option of each question, shown after answering


class SocialAnswerResponse(BaseModel):
    success: bool = True
    data: SocialAnswerOut
