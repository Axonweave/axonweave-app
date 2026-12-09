"""intelligence learner_model insight dismissals

Insight cards the learner dismissed (card key only).

Revision ID: 0036
Revises: 0035
Create Date: 2026-12-09

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0036"
down_revision: str | None = "0035"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "insight_dismissals",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("card_key", sa.String(40), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.UniqueConstraint("user_id", "card_key", name="uq_insight_dismissals_key"),
    )
    op.create_index("ix_insight_dismissals_user_id", "insight_dismissals", ["user_id"])


def downgrade() -> None:
    op.drop_index("ix_insight_dismissals_user_id", table_name="insight_dismissals")
    op.drop_table("insight_dismissals")
