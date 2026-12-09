"""Tables of the learner_model module: small per-learner facts the learner gave us themselves."""

import uuid
from datetime import date, datetime

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    String,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class LearnerGoal(TimestampMixin, Base):
    """One row per learner: an optional goal and preferred study hours. Skipping is recorded."""

    __tablename__ = "learner_goals"
    __table_args__ = (
        CheckConstraint(
            "goal IS NULL OR goal IN ('exam', 'mastery', 'catch_up', 'curiosity')",
            name="ck_learner_goals_goal",
        ),
        CheckConstraint(
            "(preferred_start_hour IS NULL AND preferred_end_hour IS NULL) OR "
            "(preferred_start_hour BETWEEN 0 AND 23 AND preferred_end_hour BETWEEN 0 AND 23)",
            name="ck_learner_goals_hours",
        ),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    goal: Mapped[str | None] = mapped_column(String(16), nullable=True)
    preferred_start_hour: Mapped[int | None] = mapped_column(Integer, nullable=True)
    preferred_end_hour: Mapped[int | None] = mapped_column(Integer, nullable=True)
    skipped_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class SubjectExam(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """An exam date for one of the learner's subjects."""

    __tablename__ = "subject_exams"
    __table_args__ = (
        UniqueConstraint("user_id", "subject_id", name="uq_subject_exams_user_subject"),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    subject_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("subjects.id", ondelete="CASCADE"), nullable=False
    )
    exam_date: Mapped[date] = mapped_column(Date, nullable=False)


class MisconceptionCluster(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """A group of concepts the learner mixes up, with a short model-written label and example.
    Holds concept ids and model text only; never anything the learner typed."""

    __tablename__ = "misconception_clusters"
    __table_args__ = (
        UniqueConstraint(
            "user_id", "subject_id", "cluster_key", name="uq_misconception_clusters_key"
        ),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    subject_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("subjects.id", ondelete="CASCADE"), nullable=False
    )
    cluster_key: Mapped[str] = mapped_column(String(64), nullable=False)
    concept_ids: Mapped[list[str]] = mapped_column(JSONB, nullable=False)
    label: Mapped[str] = mapped_column(String(80), nullable=False)
    example: Mapped[str] = mapped_column(String(240), nullable=False)


class InsightDismissal(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """An insight card the learner dismissed, so it is not shown again."""

    __tablename__ = "insight_dismissals"
    __table_args__ = (UniqueConstraint("user_id", "card_key", name="uq_insight_dismissals_key"),)

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    card_key: Mapped[str] = mapped_column(String(40), nullable=False)
