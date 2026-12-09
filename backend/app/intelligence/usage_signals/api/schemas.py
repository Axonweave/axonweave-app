"""Request and response shapes of the usage_signals endpoints (names prefixed `UsageSignals` so the
generated frontend types never collide)."""

from __future__ import annotations

import uuid
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from app.intelligence.learner_lab.data.models import MAX_HINTS, MAX_LATENCY_MS
from app.intelligence.shared.schemas import RecordedOut

BrowserKind = Literal[
    "page_open",
    "feature_open",
    "session_start",
    "session_end",
    "session_abandon",
    "revision_open",
    "doubt",
    "hint_request",
    "study_mode",
]
Source = Literal["quiz", "flashcard", "tutor", "revision_studio", "doubt_popup", "app"]
MAX_BATCH = 50


class UsageSignalsEventIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    kind: BrowserKind
    source: Source = "app"
    subject_id: uuid.UUID | None = None
    concept_id: uuid.UUID | None = None
    latency_ms: int | None = Field(default=None, ge=0, le=MAX_LATENCY_MS)
    hints_used: int = Field(default=0, ge=0, le=MAX_HINTS)
    meta: dict[str, Any] = Field(default_factory=dict, max_length=4)


class UsageSignalsBatchIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    events: list[UsageSignalsEventIn] = Field(min_length=1, max_length=MAX_BATCH)


class UsageSignalsBatchResponse(BaseModel):
    success: bool = True
    data: RecordedOut


class UsageSignalsSignalOut(BaseModel):
    key: str
    description: str
    module: str
    on: bool  # false when this learner switched it off
    kinds: list[str]  # event kinds that belong to this signal


class UsageSignalsListOut(BaseModel):
    tracking_enabled: bool
    signals: list[UsageSignalsSignalOut]


class UsageSignalsListResponse(BaseModel):
    success: bool = True
    data: UsageSignalsListOut


class UsageSignalsTimingOut(BaseModel):
    concept_id: str
    name: str
    answers: int
    median_ms: int
    slow_correct: int
    correct: int
    shaky: bool
    basis: str  # "concept" or "overall"


class UsageSignalsShakyOut(BaseModel):
    evidence_weight: float  # how lightly mastery should count this
    concepts: list[UsageSignalsTimingOut]


class UsageSignalsShakyResponse(BaseModel):
    success: bool = True
    data: UsageSignalsShakyOut


class UsageSignalsEnactmentOut(BaseModel):
    offer: bool
    reason: str
    questions_available: bool


class UsageSignalsEnactmentResponse(BaseModel):
    success: bool = True
    data: UsageSignalsEnactmentOut


class UsageSignalsAttentionOut(BaseModel):
    chunk_minutes: int
    break_after_minutes: int
    basis: str  # "history" or "default"
    spans: int


class UsageSignalsAttentionResponse(BaseModel):
    success: bool = True
    data: UsageSignalsAttentionOut


class UsageSignalsStyleOut(BaseModel):
    style: str
    uses: int
    repairs: int
    repair_rate: float


class UsageSignalsRepairOut(BaseModel):
    preferred: str | None
    basis: str  # "history" or "default"
    styles: list[UsageSignalsStyleOut]


class UsageSignalsRepairResponse(BaseModel):
    success: bool = True
    data: UsageSignalsRepairOut


class UsageSignalsRangeOut(BaseModel):
    start: int
    end: int


class UsageSignalsRangesResponse(BaseModel):
    success: bool = True
    data: list[UsageSignalsRangeOut]


class UsageSignalsDoubtOut(BaseModel):
    message_id: uuid.UUID
    conversation_id: uuid.UUID
    start: int
    end: int
    snippet: str  # read from the answer at request time, not stored


class UsageSignalsDoubtsResponse(BaseModel):
    success: bool = True
    data: list[UsageSignalsDoubtOut]
