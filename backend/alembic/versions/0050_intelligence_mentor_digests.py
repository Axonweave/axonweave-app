"""intelligence mentor digests

A snapshot list of doubt titles and statuses, shared through a hashed, expiring, revocable token.

Revision ID: 0050
Revises: 0049
Create Date: 2026-12-10

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0050"
down_revision: str | None = "0049"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "mentor_digests",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "owner_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("token_hash", sa.String(64), nullable=False),
        sa.Column("digest", postgresql.JSONB(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_mentor_digests_owner_id", "mentor_digests", ["owner_id"])
    op.create_index("ix_mentor_digests_token_hash", "mentor_digests", ["token_hash"], unique=True)


def downgrade() -> None:
    op.drop_index("ix_mentor_digests_token_hash", table_name="mentor_digests")
    op.drop_index("ix_mentor_digests_owner_id", table_name="mentor_digests")
    op.drop_table("mentor_digests")
