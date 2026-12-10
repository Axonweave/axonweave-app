"""intelligence local-first profile

A per-learner switch on user_preferences, and daily counts sent by the learner's device.

Revision ID: 0046
Revises: 0045
Create Date: 2026-12-10

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0046"
down_revision: str | None = "0045"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "user_preferences",
        sa.Column("local_profile", sa.Boolean(), nullable=False, server_default=sa.false()),
    )
    op.create_table(
        "local_profile_days",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("day", sa.Date(), nullable=False),
        sa.Column("events", sa.Integer(), nullable=False),
        sa.UniqueConstraint("user_id", "day", name="uq_local_profile_days_day"),
        sa.CheckConstraint("events >= 0", name="ck_local_profile_counts"),
    )
    op.create_index("ix_local_profile_days_user_id", "local_profile_days", ["user_id"])


def downgrade() -> None:
    op.drop_index("ix_local_profile_days_user_id", table_name="local_profile_days")
    op.drop_table("local_profile_days")
    op.drop_column("user_preferences", "local_profile")
