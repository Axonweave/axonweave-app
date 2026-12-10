"""intelligence learner link choices

The learner's own accept / reject / add decisions on links of their map. The extracted graph is
never changed.

Revision ID: 0044
Revises: 0043
Create Date: 2026-12-10

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0044"
down_revision: str | None = "0043"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "learner_link_choices",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("source_node_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("target_node_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("relationship_type", sa.String(24), nullable=False),
        sa.Column("action", sa.String(8), nullable=False),
        sa.Column("label", sa.String(120), nullable=True),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.ForeignKeyConstraint(
            ["source_node_id", "user_id"],
            ["knowledge_nodes.id", "knowledge_nodes.user_id"],
            ondelete="CASCADE",
            name="fk_learner_link_choices_source_owner",
        ),
        sa.ForeignKeyConstraint(
            ["target_node_id", "user_id"],
            ["knowledge_nodes.id", "knowledge_nodes.user_id"],
            ondelete="CASCADE",
            name="fk_learner_link_choices_target_owner",
        ),
        sa.UniqueConstraint(
            "user_id",
            "source_node_id",
            "target_node_id",
            "relationship_type",
            name="uq_learner_link_choices_link",
        ),
        sa.CheckConstraint("source_node_id <> target_node_id", name="ck_learner_link_choices_self"),
        sa.CheckConstraint(
            "action IN ('accept', 'reject', 'add')", name="ck_learner_link_choices_action"
        ),
    )
    op.create_index("ix_learner_link_choices_user_id", "learner_link_choices", ["user_id"])


def downgrade() -> None:
    op.drop_index("ix_learner_link_choices_user_id", table_name="learner_link_choices")
    op.drop_table("learner_link_choices")
