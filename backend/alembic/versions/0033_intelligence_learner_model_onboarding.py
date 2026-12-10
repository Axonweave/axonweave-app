"""intelligence learner_model onboarding

Per-learner onboarding answers (goal, preferred study hours, skipped) and an exam date per subject.

Revision ID: 0033
Revises: 0032
Create Date: 2026-12-09

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0033"
down_revision: str | None = "0032"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "learner_goals",
        sa.Column(
            "user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column("goal", sa.String(16), nullable=True),
        sa.Column("preferred_start_hour", sa.Integer(), nullable=True),
        sa.Column("preferred_end_hour", sa.Integer(), nullable=True),
        sa.Column("skipped_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.CheckConstraint(
            "goal IS NULL OR goal IN ('exam', 'mastery', 'catch_up', 'curiosity')",
            name="ck_learner_goals_goal",
        ),
        sa.CheckConstraint(
            "(preferred_start_hour IS NULL AND preferred_end_hour IS NULL) OR "
            "(preferred_start_hour BETWEEN 0 AND 23 AND preferred_end_hour BETWEEN 0 AND 23)",
            name="ck_learner_goals_hours",
        ),
    )
    op.create_table(
        "subject_exams",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "subject_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("subjects.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("exam_date", sa.Date(), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.UniqueConstraint("user_id", "subject_id", name="uq_subject_exams_user_subject"),
    )
    op.create_index("ix_subject_exams_id", "subject_exams", ["id"])


def downgrade() -> None:
    op.drop_index("ix_subject_exams_id", table_name="subject_exams")
    op.drop_table("subject_exams")
    op.drop_table("learner_goals")
