"""Tables of the tutor_policy module: per-learner tutor settings."""

import uuid
from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Integer, String
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class TutorSettings(TimestampMixin, Base):
    """One row per learner. A missing row means the defaults."""

    __tablename__ = "tutor_settings"
    __table_args__ = (
        CheckConstraint("try_first IN ('on', 'light', 'off')", name="ck_tutor_settings_try_first"),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    try_first: Mapped[str] = mapped_column(String(8), nullable=False, default="light")
    language_mix: Mapped[str | None] = mapped_column(String(24), nullable=True)


class DoubtCheck(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """One check question after a doubt. The answer key stays here until the learner answers."""

    __tablename__ = "doubt_checks"

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    message_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("messages.id", ondelete="CASCADE"), nullable=False
    )
    question: Mapped[str] = mapped_column(String(240), nullable=False)
    options: Mapped[list[str]] = mapped_column(JSONB, nullable=False)
    correct_index: Mapped[int] = mapped_column(Integer, nullable=False)
    chosen_index: Mapped[int | None] = mapped_column(Integer, nullable=True)
    answered_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
