"""intelligence shared maps

Read-only snapshots of a revision map, reachable through a hashed, expiring, revocable token.

Revision ID: 0049
Revises: 0048
Create Date: 2026-12-10

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0049"
down_revision: str | None = "0048"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "shared_maps",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "owner_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("token_hash", sa.String(64), nullable=False),
        sa.Column("snapshot", postgresql.JSONB(), nullable=False),
        sa.Column("includes_notes", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_shared_maps_owner_id", "shared_maps", ["owner_id"])
    op.create_index("ix_shared_maps_token_hash", "shared_maps", ["token_hash"], unique=True)


def downgrade() -> None:
    op.drop_index("ix_shared_maps_token_hash", table_name="shared_maps")
    op.drop_index("ix_shared_maps_owner_id", table_name="shared_maps")
    op.drop_table("shared_maps")
