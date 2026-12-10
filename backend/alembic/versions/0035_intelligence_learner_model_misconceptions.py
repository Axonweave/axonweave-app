"""intelligence learner_model misconceptions

Named groups of concepts a learner mixes up (concept ids plus a model-written label and example).

Revision ID: 0035
Revises: 0034
Create Date: 2026-12-09

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0035"
down_revision: str | None = "0034"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "misconception_clusters",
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
        sa.Column("cluster_key", sa.String(64), nullable=False),
        sa.Column("concept_ids", postgresql.JSONB(), nullable=False),
        sa.Column("label", sa.String(80), nullable=False),
        sa.Column("example", sa.String(240), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.UniqueConstraint(
            "user_id", "subject_id", "cluster_key", name="uq_misconception_clusters_key"
        ),
    )
    op.create_index("ix_misconception_clusters_user_id", "misconception_clusters", ["user_id"])


def downgrade() -> None:
    op.drop_index("ix_misconception_clusters_user_id", table_name="misconception_clusters")
    op.drop_table("misconception_clusters")
