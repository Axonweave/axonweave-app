"""intelligence note rewrites

A fresh wording of a Revision Studio note; the note itself is never changed.

Revision ID: 0041
Revises: 0040
Create Date: 2026-12-09

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0041"
down_revision: str | None = "0040"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "note_rewrites",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "note_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("revision_notes.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("style", sa.String(16), nullable=False),
        sa.Column("body", sa.String(90), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
    )
    op.create_index("ix_note_rewrites_user_id", "note_rewrites", ["user_id"])
    op.create_index("ix_note_rewrites_note_id", "note_rewrites", ["note_id"])


def downgrade() -> None:
    op.drop_index("ix_note_rewrites_note_id", table_name="note_rewrites")
    op.drop_index("ix_note_rewrites_user_id", table_name="note_rewrites")
    op.drop_table("note_rewrites")
