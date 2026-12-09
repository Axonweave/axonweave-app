"""intelligence flaw exercises

Spot-the-mistake exercises; the flaw position stays server-side until answered.

Revision ID: 0042
Revises: 0041
Create Date: 2026-12-09

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0042"
down_revision: str | None = "0041"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "flaw_exercises",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("concept_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("sentences", postgresql.JSONB, nullable=False),
        sa.Column("flaw_index", sa.Integer, nullable=False),
        sa.Column("correction", sa.String(220), nullable=False),
        sa.Column("chosen_index", sa.Integer, nullable=True),
        sa.Column("answered_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
    )
    op.create_index("ix_flaw_exercises_user_id", "flaw_exercises", ["user_id"])


def downgrade() -> None:
    op.drop_index("ix_flaw_exercises_user_id", table_name="flaw_exercises")
    op.drop_table("flaw_exercises")
