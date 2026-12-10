"""Request and response shapes of the graph_learning module."""

import uuid
from typing import Literal

from pydantic import BaseModel, Field


class GraphLinkOut(BaseModel):
    choice_id: uuid.UUID | None  # None for an untouched extracted link
    other_id: uuid.UUID
    other_name: str
    relationship_type: str
    outgoing: bool  # True when the open concept is the source of the link
    status: str  # "extracted", "accepted", "rejected" or "added"
    origin: str  # "extracted" or "learner"
    label: str | None  # the learner's own wording, if any


class GraphLinksOut(BaseModel):
    concept_id: uuid.UUID
    name: str
    links: list[GraphLinkOut]


class GraphLinksResponse(BaseModel):
    success: bool = True
    data: GraphLinksOut


class GraphChoiceIn(BaseModel):
    other_id: uuid.UUID
    relationship_type: str = Field(min_length=1, max_length=24)
    outgoing: bool = True
    action: Literal["accept", "reject", "add"]
    label: str | None = Field(default=None, max_length=300)


class GraphRelatedOut(BaseModel):
    concept_id: uuid.UUID
    name: str
    subject_id: uuid.UUID
    subject_name: str
    similarity: float
    quote: str  # the other concept's own verified source quote


class GraphRelatedListOut(BaseModel):
    concept_id: uuid.UUID
    suggestions: list[GraphRelatedOut]


class GraphRelatedResponse(BaseModel):
    success: bool = True
    data: GraphRelatedListOut
