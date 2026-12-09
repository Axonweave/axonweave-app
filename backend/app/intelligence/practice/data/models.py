"""Tables of the practice module."""

import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class NoteRewrite(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """A fresh wording of a Revision Studio note in another style. The note itself is untouched."""

    __tablename__ = "note_rewrites"

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    note_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("revision_notes.id", ondelete="CASCADE"), nullable=False
    )
    style: Mapped[str] = mapped_column(String(16), nullable=False)
    body: Mapped[str] = mapped_column(String(90), nullable=False)


class FlawExercise(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """One spot-the-mistake exercise. The flaw position stays here until the learner answers."""

    __tablename__ = "flaw_exercises"

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    concept_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    sentences: Mapped[list[str]] = mapped_column(JSONB, nullable=False)
    flaw_index: Mapped[int] = mapped_column(Integer, nullable=False)
    correction: Mapped[str] = mapped_column(String(220), nullable=False)
    chosen_index: Mapped[int | None] = mapped_column(Integer, nullable=True)
    answered_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
