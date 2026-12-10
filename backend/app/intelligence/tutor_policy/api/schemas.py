"""Shapes of the tutor_policy endpoints (names prefixed `TutorPolicy`)."""

import uuid
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class TutorPolicyTryFirstIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    mode: Literal["on", "light", "off"]


class TutorPolicyTryFirstOut(BaseModel):
    mode: Literal["on", "light", "off"]
    last_level: int | None  # level of the latest decision (0 ask to try ... 4 full answer)
    show_answer_link: bool  # offer a "Show me the answer" link


class TutorPolicyTryFirstResponse(BaseModel):
    success: bool = True
    data: TutorPolicyTryFirstOut


class TutorPolicyLanguageIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    mix: str


class TutorPolicyLanguageOut(BaseModel):
    mix: str
    options: list[str]


class TutorPolicyLanguageResponse(BaseModel):
    success: bool = True
    data: TutorPolicyLanguageOut


class TutorPolicyCheckIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    message_id: uuid.UUID
    selected_text: str = Field(default="", max_length=2000)


class TutorPolicyCheckOut(BaseModel):
    id: uuid.UUID
    question: str
    options: list[str]  # the answer key is not included


class TutorPolicyCheckResponse(BaseModel):
    success: bool = True
    data: TutorPolicyCheckOut


class TutorPolicyCheckAnswerIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    choice: int = Field(ge=0, le=9)


class TutorPolicyCheckAnswerOut(BaseModel):
    correct: bool
    correct_index: int


class TutorPolicyCheckAnswerResponse(BaseModel):
    success: bool = True
    data: TutorPolicyCheckAnswerOut


class TutorPolicySetOut(BaseModel):
    id: uuid.UUID
    title: str


class TutorPolicySetsResponse(BaseModel):
    success: bool = True
    data: list[TutorPolicySetOut]


class TutorPolicyCardIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    message_id: uuid.UUID
    set_id: uuid.UUID
    passage: str = Field(min_length=1, max_length=2000)
    explanation: str = Field(min_length=1, max_length=6000)


class TutorPolicyCardOut(BaseModel):
    card_id: uuid.UUID
    set_id: uuid.UUID


class TutorPolicyCardResponse(BaseModel):
    success: bool = True
    data: TutorPolicyCardOut


class TutorPolicyTeachBackIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    concept_id: uuid.UUID
    explanation: str = Field(min_length=1, max_length=2000)


class TutorPolicyMissingOut(BaseModel):
    id: int
    point: str


class TutorPolicyTeachBackOut(BaseModel):
    score: float  # share of the source's key ideas the explanation covered
    covered: list[str]
    missing: list[TutorPolicyMissingOut]


class TutorPolicyTeachBackResponse(BaseModel):
    success: bool = True
    data: TutorPolicyTeachBackOut
