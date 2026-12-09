"""intelligence usage_signals doubted passages

Character ranges of tutor answers the learner doubted (offsets only, no text).

Revision ID: 0034
Revises: 0033
Create Date: 2026-12-09

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0034"
down_revision: str | None = "0033"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "doubted_passages",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "message_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("messages.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("start_offset", sa.Integer(), nullable=False),
        sa.Column("end_offset", sa.Integer(), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.UniqueConstraint(
            "user_id", "message_id", "start_offset", "end_offset", name="uq_doubted_passages_range"
        ),
    )
    op.create_index("ix_doubted_passages_user_id", "doubted_passages", ["user_id"])
    op.create_index("ix_doubted_passages_message_id", "doubted_passages", ["message_id"])


def downgrade() -> None:
    op.drop_index("ix_doubted_passages_message_id", table_name="doubted_passages")
    op.drop_index("ix_doubted_passages_user_id", table_name="doubted_passages")
    op.drop_table("doubted_passages")
