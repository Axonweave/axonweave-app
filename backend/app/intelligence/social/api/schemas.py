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


class SocialMapCreateIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    subject_id: uuid.UUID
    include_notes: bool = False  # note text is shared only when this is true
    days: int | None = Field(default=None, ge=1, le=30)


class SocialMapOut(BaseModel):
    id: uuid.UUID
    name: str
    includes_notes: bool
    created_at: dt.datetime
    expires_at: dt.datetime
    token: str | None  # shown once, when the link is made


class SocialMapResponse(BaseModel):
    success: bool = True
    data: SocialMapOut


class SocialMapListResponse(BaseModel):
    success: bool = True
    data: list[SocialMapOut]


class SocialMapViewIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    token: str = Field(min_length=10, max_length=200)


class SocialMapTopicOut(BaseModel):
    no: int
    title: str
    layout: str


class SocialMapNoteOut(BaseModel):
    no: int
    topic: int
    title: str
    body: str | None  # None unless the sender chose to include note text


class SocialMapLinkOut(BaseModel):
    from_: int = Field(alias="from")
    to: int
    relation: str

    model_config = ConfigDict(populate_by_name=True)


class SocialMapSnapshotOut(BaseModel):
    name: str
    includes_notes: bool
    expires_at: dt.datetime
    topics: list[SocialMapTopicOut]
    notes: list[SocialMapNoteOut]
    links: list[SocialMapLinkOut]


class SocialMapSnapshotResponse(BaseModel):
    success: bool = True
    data: SocialMapSnapshotOut


class SocialDigestOut(BaseModel):
    id: uuid.UUID
    created_at: dt.datetime
    expires_at: dt.datetime
    open: int  # doubts still open when it was made
    token: str | None  # shown once, when the link is made


class SocialDigestResponse(BaseModel):
    success: bool = True
    data: SocialDigestOut


class SocialDigestListResponse(BaseModel):
    success: bool = True
    data: list[SocialDigestOut]


class SocialDigestItemOut(BaseModel):
    title: str  # the conversation title; never the answer or the learner's words
    status: str  # "open", "tried" or "cleared"
    doubts: int


class SocialDigestViewOut(BaseModel):
    open: int
    expires_at: dt.datetime
    items: list[SocialDigestItemOut]


class SocialDigestViewResponse(BaseModel):
    success: bool = True
    data: SocialDigestViewOut
