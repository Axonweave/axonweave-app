"""Learner Lab study events (Stage B1, docs/LEARNER_LAB.md).

One row per thing a learner did: an answer, a recall, a doubt, a session start. It never stores free
text (no questions, no answers, no prompts) and has no foreign key to the thing that was asked, only
to the subject and concept the learner was working on. The learner can delete all of it at any time.
"""

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base, UUIDPrimaryKeyMixin

# Same vocabulary as app/learner_lab/contracts.py (copied: the lab never imports the app).
# Reference list of the first eight ideas' kinds. The allowed kinds are now kept in the signal
# registry (app/intelligence/shared/signals.py), not in a database constraint.
LEARNER_EVENT_KINDS = (
    "answer",
    "recall",
    "doubt",
    "hint_request",
    "session_start",
    "session_end",
    "revision_open",
)
LEARNER_EVENT_SOURCES = ("quiz", "flashcard", "tutor", "revision_studio", "doubt_popup", "app")
MAX_LATENCY_MS = 3_600_000  # an hour: anything longer is not a response time
MAX_HINTS = 20


def _sql(values: tuple[str, ...]) -> str:
    return ", ".join(f"'{v}'" for v in values)


class LearnerEvent(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "learner_events"
    __table_args__ = (
        CheckConstraint(
            f"latency_ms IS NULL OR (latency_ms >= 0 AND latency_ms <= {MAX_LATENCY_MS})",
            name="ck_learner_events_latency",
        ),
        CheckConstraint(
            "difficulty IS NULL OR (difficulty >= 0 AND difficulty <= 1)",
            name="ck_learner_events_difficulty",
        ),
        CheckConstraint(
            f"hints_used >= 0 AND hints_used <= {MAX_HINTS}", name="ck_learner_events_hints"
        ),
        Index("ix_learner_events_user_created", "user_id", "created_at"),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    # The learner's subject and concept, when known. They are kept as a hint for later analysis and
    # simply forgotten (set null) if the subject or concept is deleted.
    subject_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("subjects.id", ondelete="SET NULL"), nullable=True
    )
    concept_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("knowledge_nodes.id", ondelete="SET NULL"), nullable=True
    )
    kind: Mapped[str] = mapped_column(String(24), nullable=False)
    source: Mapped[str] = mapped_column(String(24), nullable=False)
    correct: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    latency_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    difficulty: Mapped[float | None] = mapped_column(Float, nullable=True)
    # Ids, counts and short tokens only (never free text); keys are checked per kind in code.
    meta: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    hints_used: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
