"""Schemas for the Revision Studio API. Input is validated here (a layout must be one of the six
known types, a note line is capped); the client never supplies a user id, and every id it does
supply is ownership-checked in the service. Source quotes are returned as plain text."""

import uuid
from datetime import datetime
from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, ConfigDict, Field

from app.models.revision_studio import LAYOUT_TYPES

LayoutLiteral = Literal[LAYOUT_TYPES]  # type: ignore[valid-type]
StudioStateLiteral = Literal["remembered", "shaky", "forgotten", "not_tested"]
RecallLiteral = Literal["got_it", "forgot"]


def _clean(value: str) -> str:
    return " ".join(value.split())


StudioNoteBody = Annotated[str, Field(min_length=1, max_length=90), AfterValidator(_clean)]


# requests ────────────────────────────────────────────────────────────────────


class StudioTopicPatch(BaseModel):
    model_config = ConfigDict(extra="forbid")

    # null clears the override and returns to the computed layout
    layout_override: LayoutLiteral | None


class StudioNotePatch(BaseModel):
    model_config = ConfigDict(extra="forbid")

    body: StudioNoteBody


class StudioRecallRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    result: RecallLiteral
    confidence: Literal["sure", "unsure", "guess"] | None = None  # optional, before the answer


# responses ───────────────────────────────────────────────────────────────────


class StudioMasterySummaryOut(BaseModel):
    counts: dict[StudioStateLiteral, int]
    average: float | None
    needs_review: int


class StudioTopicSummaryOut(BaseModel):
    id: uuid.UUID
    key: str
    title: str
    chapter_id: uuid.UUID | None
    parent_topic_id: uuid.UUID | None
    layout_type: LayoutLiteral
    status: Literal["fresh", "stale"]
    note_count: int
    mastery: StudioMasterySummaryOut


class StudioTopicLinkOut(BaseModel):
    from_topic_id: uuid.UUID
    to_topic_id: uuid.UUID
    count: int


class StudioOverviewOut(BaseModel):
    subject_id: uuid.UUID
    built: bool
    updating: bool
    topics: list[StudioTopicSummaryOut]
    links: list[StudioTopicLinkOut]
    needs_review: int
    note_count: int
    new_since_visit: int
    first_new_topic_id: uuid.UUID | None
    last_visit_at: datetime | None


class StudioOverviewResponse(BaseModel):
    success: bool = True
    data: StudioOverviewOut


class StudioNoteSourceOut(BaseModel):
    document_id: uuid.UUID
    document_name: str
    page_number: int | None
    slide_number: int | None


class StudioNoteOut(BaseModel):
    id: uuid.UUID
    topic_id: uuid.UUID
    concept_id: uuid.UUID
    title: str
    body: str
    body_source: Literal["generated", "user_edited"]
    source_quote: str
    source_chunk_id: uuid.UUID | None
    source: StudioNoteSourceOut | None
    sort_order: int
    state: StudioStateLiteral
    mastery_state: str
    mastery_estimate: float | None
    is_new: bool


class StudioEdgeOut(BaseModel):
    id: uuid.UUID
    from_note_id: uuid.UUID
    to_note_id: uuid.UUID
    relation_type: str
    label: str
    confidence: float | None
    source_quote: str | None


class StudioSourceCountOut(BaseModel):
    document_name: str
    notes: int


class StudioSubTopicOut(BaseModel):
    id: uuid.UUID
    title: str
    note_count: int


class StudioTopicDetailOut(BaseModel):
    id: uuid.UUID
    subject_id: uuid.UUID
    key: str
    title: str
    parent_topic_id: uuid.UUID | None
    layout_type: LayoutLiteral
    computed_layout: LayoutLiteral
    layout_reason: str
    layout_override: LayoutLiteral | None
    status: Literal["fresh", "stale"]
    updated_at: datetime
    source_counts: list[StudioSourceCountOut]
    notes: list[StudioNoteOut]
    edges: list[StudioEdgeOut]
    sub_topics: list[StudioSubTopicOut]
    mastery: StudioMasterySummaryOut


class StudioTopicDetailResponse(BaseModel):
    success: bool = True
    data: StudioTopicDetailOut


class StudioNoteResponse(BaseModel):
    success: bool = True
    data: StudioNoteOut


class StudioRecallOut(BaseModel):
    note: StudioNoteOut
    topic_id: uuid.UUID
    mastery: StudioMasterySummaryOut


class StudioRecallResponse(BaseModel):
    success: bool = True
    data: StudioRecallOut


class StudioRefreshOut(BaseModel):
    topics: int
    created: int
    removed: int
    stale: int
    queued: bool


class StudioRefreshResponse(BaseModel):
    success: bool = True
    data: StudioRefreshOut


class StudioSessionItemOut(BaseModel):
    note: StudioNoteOut
    topic_id: uuid.UUID
    topic_title: str
    reason: Literal["prerequisite", "weak"]


class StudioSessionOut(BaseModel):
    minutes: int
    total_needing_review: int
    items: list[StudioSessionItemOut]


class StudioSessionResponse(BaseModel):
    success: bool = True
    data: StudioSessionOut


class StudioVisitResponse(BaseModel):
    success: bool = True
