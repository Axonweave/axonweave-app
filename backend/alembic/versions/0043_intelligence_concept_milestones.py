"""intelligence concept milestones

Mastery milestones per concept, used to show a quiet win message at most once a day.

Revision ID: 0043
Revises: 0042
Create Date: 2026-12-10

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0043"
down_revision: str | None = "0042"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "concept_milestones",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "concept_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("knowledge_nodes.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("kind", sa.String(10), nullable=False),
        sa.Column("reached_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("shown_at", sa.DateTime(timezone=True), nullable=True),
        sa.UniqueConstraint("user_id", "concept_id", "kind", name="uq_concept_milestones_kind"),
        sa.CheckConstraint(
            "kind IN ('weak', 'strong', 'recovered')", name="ck_concept_milestones_kind"
        ),
    )
    op.create_index("ix_concept_milestones_user_id", "concept_milestones", ["user_id"])


def downgrade() -> None:
    op.drop_index("ix_concept_milestones_user_id", table_name="concept_milestones")
    op.drop_table("concept_milestones")
