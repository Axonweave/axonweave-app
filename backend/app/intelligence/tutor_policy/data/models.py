"""Tables of the tutor_policy module: per-learner tutor settings."""

import uuid

from sqlalchemy import CheckConstraint, ForeignKey, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base, TimestampMixin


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
