"""Tables of the trust module."""

import uuid
from datetime import date, datetime

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base, UUIDPrimaryKeyMixin


class PersonalExperiment(UUIDPrimaryKeyMixin, Base):
    """One learner's "a week without a feature" experiment. Dates and a word; no content."""

    __tablename__ = "personal_experiments"
    __table_args__ = (
        CheckConstraint(
            "status IN ('running', 'finished', 'stopped')", name="ck_experiments_status"
        ),
        Index(
            "uq_personal_experiments_running",
            "user_id",
            unique=True,
            postgresql_where=text("status = 'running'"),
        ),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    feature: Mapped[str] = mapped_column(String(32), nullable=False)
    status: Mapped[str] = mapped_column(String(10), nullable=False)
    consented_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    ends_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    previous_value: Mapped[str] = mapped_column(String(16), nullable=False)


class LocalProfileDay(UUIDPrimaryKeyMixin, Base):
    """One day's count sent by a learner's device in local-first mode. Counts only."""

    __tablename__ = "local_profile_days"
    __table_args__ = (
        UniqueConstraint("user_id", "day", name="uq_local_profile_days_day"),
        CheckConstraint("events >= 0", name="ck_local_profile_counts"),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    day: Mapped[date] = mapped_column(Date, nullable=False)
    events: Mapped[int] = mapped_column(Integer, nullable=False)
