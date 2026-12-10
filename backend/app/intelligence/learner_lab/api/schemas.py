"""Request and response shapes for the Learner Lab endpoints. Schema names are prefixed
`LearnerLab` so they never collide with other modules in the generated OpenAPI types."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.intelligence.learner_lab.data.models import (
    LEARNER_EVENT_SOURCES,
    MAX_HINTS,
    MAX_LATENCY_MS,
)

# What the browser may report. Answers and recalls come only from the server, where the result is
# known, so a browser cannot invent them.
ClientKind = Literal["session_start", "session_end", "revision_open", "doubt", "hint_request"]
EventSource = Literal["quiz", "flashcard", "tutor", "revision_studio", "doubt_popup", "app"]
assert set(EventSource.__args__) == set(LEARNER_EVENT_SOURCES)  # type: ignore[attr-defined]

MAX_BATCH = 50


class LearnerLabEventIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    kind: ClientKind
    source: EventSource
    subject_id: uuid.UUID | None = None
    concept_id: uuid.UUID | None = None
    latency_ms: int | None = Field(default=None, ge=0, le=MAX_LATENCY_MS)
    hints_used: int = Field(default=0, ge=0, le=MAX_HINTS)


class LearnerLabBatchIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    events: list[LearnerLabEventIn] = Field(min_length=1, max_length=MAX_BATCH)


class LearnerLabBatchOut(BaseModel):
    recorded: int


class LearnerLabBatchResponse(BaseModel):
    success: bool = True
    data: LearnerLabBatchOut


class LearnerLabSettingsIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    tracking_enabled: bool


class LearnerLabSettingsOut(BaseModel):
    available: bool
    tracking_enabled: bool
    decided: bool  # the learner has answered the one-time consent card
    event_count: int


class LearnerLabSettingsResponse(BaseModel):
    success: bool = True
    data: LearnerLabSettingsOut


class LearnerLabProfileOut(BaseModel):
    tracking_enabled: bool
    event_count: int
    summary: str
    median_latency_ms: int | None
    hint_rate: float | None
    preferred_session_minutes: int | None
    forgetting_confidence: str | None


class LearnerLabProfileResponse(BaseModel):
    success: bool = True
    data: LearnerLabProfileOut


class LearnerLabDeleteOut(BaseModel):
    deleted: int


class LearnerLabDeleteResponse(BaseModel):
    success: bool = True
    data: LearnerLabDeleteOut


class LearnerLabShadowRowOut(BaseModel):
    concept_id: str
    name: str
    current_mastery: float
    shadow_mastery: float
    difference: float
    evidence_count: int
    prerequisite_lift: float
    forgetting_drop: float


class LearnerLabShadowOut(BaseModel):
    mode: Literal["shadow"]
    concepts: int
    moved_by_ten_points: int
    rows: list[LearnerLabShadowRowOut]


class LearnerLabShadowResponse(BaseModel):
    success: bool = True
    data: LearnerLabShadowOut


class LearnerLabSuspectOut(BaseModel):
    concept_id: str
    name: str
    suspicion: float
    path: list[str]
    reason: str
    why: str | None = None  # 'Suggested because ...' while trust.explain_why is on


class LearnerLabDiagnosisOut(BaseModel):
    concept_id: str
    name: str
    note: str
    suspects: list[LearnerLabSuspectOut]


class LearnerLabDiagnosisResponse(BaseModel):
    success: bool = True
    data: LearnerLabDiagnosisOut


class LearnerLabPlanItemOut(BaseModel):
    concept_id: str
    name: str
    minutes: float
    predicted_recall: float
    reason: str
    why: str | None = None


class LearnerLabPlanOut(BaseModel):
    budget_minutes: int
    total_minutes: float
    practised_concepts: int
    items: list[LearnerLabPlanItemOut]


class LearnerLabPlanResponse(BaseModel):
    success: bool = True
    data: LearnerLabPlanOut


class LearnerLabHintIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    concept_id: uuid.UUID | None = None
    attempts_this_question: int = Field(default=0, ge=0, le=50)
    seconds_since_question: float = Field(default=0, ge=0, le=86_400)
    hints_already: int = Field(default=0, ge=0, le=MAX_HINTS)
    is_exam_mode: bool = False
    learner_asked_for_answer: bool = False
    is_doubt_popup: bool = False


class LearnerLabHintOut(BaseModel):
    level: int
    level_name: Literal["ask_to_try", "nudge", "hint", "worked_step", "full_answer"]
    reason: str
    allow_skip: bool
    instruction: str


class LearnerLabHintResponse(BaseModel):
    success: bool = True
    data: LearnerLabHintOut


class LearnerLabAbilityTopicOut(BaseModel):
    topic: str
    rating: int
    answers: int
    chance_on_a_medium_question: float


class LearnerLabAbilityOut(BaseModel):
    baseline: int
    answers_used: int
    topics: list[LearnerLabAbilityTopicOut]


class LearnerLabAbilityResponse(BaseModel):
    success: bool = True
    data: LearnerLabAbilityOut


class LearnerLabNudgeOut(BaseModel):
    sends_anything: Literal[False]
    would_send_now: bool
    reason: str
    next_check_at: datetime | None
    due_cards: int
    usual_window_start_hour: int | None
    events_used: int
    message: str | None


class LearnerLabNudgeResponse(BaseModel):
    success: bool = True
    data: LearnerLabNudgeOut
