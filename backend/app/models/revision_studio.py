"""Revision Studio tables (docs/REVISION_STUDIO.md).

A topic is a small group (at most 8 concepts) of one subject's knowledge graph; a note is the
one-line sticky note for one concept of that topic. Both are derived data: they are rebuilt from the
graph, so deleting them never loses learner evidence. Ownership is enforced in the database with
composite foreign keys on `(id, user_id)`.
"""

import uuid
from datetime import datetime

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Integer,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

LAYOUT_TYPES = ("contrast", "cycle", "tree", "flow", "web", "cluster")
TOPIC_STATUSES = ("fresh", "stale")
NOTE_BODY_SOURCES = ("generated", "user_edited")
NOTE_TITLE_MAX = 40
NOTE_BODY_MAX = 90
NOTE_QUOTE_MAX = 300
MAX_NOTES_PER_TOPIC = 8


def _sql(values: tuple[str, ...]) -> str:
    return ", ".join(f"'{v}'" for v in values)


class RevisionTopic(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "revision_topics"
    __table_args__ = (
        UniqueConstraint("id", "user_id", name="uq_revision_topics_id_user"),
        UniqueConstraint("user_id", "subject_id", "key", name="uq_revision_topics_key"),
        ForeignKeyConstraint(
            ["parent_topic_id", "user_id"],
            ["revision_topics.id", "revision_topics.user_id"],
            ondelete="CASCADE",
            name="fk_revision_topics_parent_owner",
        ),
        CheckConstraint(f"layout_type IN ({_sql(LAYOUT_TYPES)})", name="ck_revision_topics_layout"),
        CheckConstraint(
            f"layout_override IS NULL OR layout_override IN ({_sql(LAYOUT_TYPES)})",
            name="ck_revision_topics_override",
        ),
        CheckConstraint(f"status IN ({_sql(TOPIC_STATUSES)})", name="ck_revision_topics_status"),
        Index("ix_revision_topics_user_subject", "user_id", "subject_id"),
        Index("ix_revision_topics_parent", "parent_topic_id"),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    subject_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("subjects.id", ondelete="CASCADE"), nullable=False
    )
    # Stable across rebuilds: a topic keeps its key while any of its concepts still exists.
    key: Mapped[str] = mapped_column(String(64), nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    chapter_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("chapters.id", ondelete="SET NULL"), nullable=True
    )
    layout_type: Mapped[str] = mapped_column(String(12), nullable=False, default="cluster")
    layout_reason: Mapped[str] = mapped_column(String(200), nullable=False, default="")
    layout_override: Mapped[str | None] = mapped_column(String(12), nullable=True)
    parent_topic_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    graph_signature: Mapped[str] = mapped_column(String(64), nullable=False, default="")
    status: Mapped[str] = mapped_column(String(8), nullable=False, default="stale")


class RevisionNote(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "revision_notes"
    __table_args__ = (
        UniqueConstraint("id", "user_id", name="uq_revision_notes_id_user"),
        UniqueConstraint("topic_id", "concept_id", name="uq_revision_notes_topic_concept"),
        ForeignKeyConstraint(
            ["topic_id", "user_id"],
            ["revision_topics.id", "revision_topics.user_id"],
            ondelete="CASCADE",
            name="fk_revision_notes_topic_owner",
        ),
        ForeignKeyConstraint(
            ["concept_id", "user_id"],
            ["knowledge_nodes.id", "knowledge_nodes.user_id"],
            ondelete="CASCADE",
            name="fk_revision_notes_concept_owner",
        ),
        CheckConstraint(
            f"body_source IN ({_sql(NOTE_BODY_SOURCES)})", name="ck_revision_notes_body_source"
        ),
        CheckConstraint(
            f"char_length(title) <= {NOTE_TITLE_MAX} AND char_length(body) <= {NOTE_BODY_MAX}",
            name="ck_revision_notes_lengths",
        ),
        Index("ix_revision_notes_user_topic", "user_id", "topic_id"),
        Index("ix_revision_notes_concept", "concept_id"),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    topic_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    concept_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    title: Mapped[str] = mapped_column(String(NOTE_TITLE_MAX), nullable=False)
    body: Mapped[str] = mapped_column(String(NOTE_BODY_MAX), nullable=False)
    body_source: Mapped[str] = mapped_column(String(12), nullable=False, default="generated")
    # Hash of (concept id, source chunk ids, prompt version); a change means "regenerate".
    generation_hash: Mapped[str] = mapped_column(String(64), nullable=False, default="")
    # No foreign key: reprocessing a document recreates its chunks (D-123). NULL for web sources.
    source_chunk_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    source_quote: Mapped[str] = mapped_column(String(NOTE_QUOTE_MAX), nullable=False, default="")
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    # When the wording or source last changed (not when the note merely moved or was re-checked).
    content_updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    # When the learner last opened the note; "New" until this catches up with content_updated_at.
    seen_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class RevisionStudioVisit(UUIDPrimaryKeyMixin, Base):
    """When a learner first and last looked at one subject's studio, so "new since you last
    visited" can be answered per learner. One row per (user, subject)."""

    __tablename__ = "revision_studio_visits"
    __table_args__ = (
        UniqueConstraint("user_id", "subject_id", name="uq_revision_visits_user_subject"),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    subject_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("subjects.id", ondelete="CASCADE"), nullable=False
    )
    first_visit_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    last_visit_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
