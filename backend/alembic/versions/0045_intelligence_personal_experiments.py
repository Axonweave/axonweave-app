"""intelligence personal experiments

One learner's "a week without a feature" experiments: dates, a status and the setting to put back.

Revision ID: 0045
Revises: 0044
Create Date: 2026-12-10

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0045"
down_revision: str | None = "0044"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "personal_experiments",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("feature", sa.String(32), nullable=False),
        sa.Column("status", sa.String(10), nullable=False),
        sa.Column("consented_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("ends_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("ended_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("previous_value", sa.String(16), nullable=False),
        sa.CheckConstraint(
            "status IN ('running', 'finished', 'stopped')", name="ck_experiments_status"
        ),
    )
    op.create_index("ix_personal_experiments_user_id", "personal_experiments", ["user_id"])
    op.create_index(
        "uq_personal_experiments_running",
        "personal_experiments",
        ["user_id"],
        unique=True,
        postgresql_where=sa.text("status = 'running'"),
    )


def downgrade() -> None:
    op.drop_index("uq_personal_experiments_running", table_name="personal_experiments")
    op.drop_index("ix_personal_experiments_user_id", table_name="personal_experiments")
    op.drop_table("personal_experiments")
