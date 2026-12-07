"""learner events

Learner Lab study events (Stage B1): one row per answer, recall, doubt or session mark, with no free
text, plus the learner's study-tracking switch and consent time on user_preferences.

Revision ID: 0031
Revises: 0030
Create Date: 2026-12-07

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0031"
down_revision: str | None = "0030"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

KINDS = (
    "'answer', 'recall', 'doubt', 'hint_request', 'session_start', 'session_end', 'revision_open'"
)
SOURCES = "'quiz', 'flashcard', 'tutor', 'revision_studio', 'doubt_popup'"


def upgrade() -> None:
    op.create_table(
        "learner_events",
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
            sa.ForeignKey("subjects.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "concept_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("knowledge_nodes.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("kind", sa.String(24), nullable=False),
        sa.Column("source", sa.String(24), nullable=False),
        sa.Column("correct", sa.Boolean(), nullable=True),
        sa.Column("latency_ms", sa.Integer(), nullable=True),
        sa.Column("difficulty", sa.Float(), nullable=True),
        sa.Column("hints_used", sa.Integer(), nullable=False, server_default="0"),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.CheckConstraint(f"kind IN ({KINDS})", name="ck_learner_events_kind"),
        sa.CheckConstraint(f"source IN ({SOURCES})", name="ck_learner_events_source"),
        sa.CheckConstraint(
            "latency_ms IS NULL OR (latency_ms >= 0 AND latency_ms <= 3600000)",
            name="ck_learner_events_latency",
        ),
        sa.CheckConstraint(
            "difficulty IS NULL OR (difficulty >= 0 AND difficulty <= 1)",
            name="ck_learner_events_difficulty",
        ),
        sa.CheckConstraint("hints_used >= 0 AND hints_used <= 20", name="ck_learner_events_hints"),
    )
    op.create_index("ix_learner_events_id", "learner_events", ["id"])
    op.create_index("ix_learner_events_user_created", "learner_events", ["user_id", "created_at"])
    op.add_column(
        "user_preferences",
        sa.Column(
            "study_tracking_enabled", sa.Boolean(), nullable=False, server_default=sa.false()
        ),
    )
    op.add_column(
        "user_preferences",
        sa.Column("study_tracking_decided_at", sa.DateTime(timezone=True), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("user_preferences", "study_tracking_decided_at")
    op.drop_column("user_preferences", "study_tracking_enabled")
    op.drop_index("ix_learner_events_user_created", table_name="learner_events")
    op.drop_index("ix_learner_events_id", table_name="learner_events")
    op.drop_table("learner_events")
