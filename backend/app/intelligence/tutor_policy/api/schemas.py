"""Shapes of the tutor_policy endpoints (names prefixed `TutorPolicy`)."""

from typing import Literal

from pydantic import BaseModel, ConfigDict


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
