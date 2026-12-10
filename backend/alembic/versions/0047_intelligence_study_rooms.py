"""intelligence study rooms

Invite-link study rooms: hashed invite token, members, and a last-seen time for the presence count.

Revision ID: 0047
Revises: 0046
Create Date: 2026-12-10

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0047"
down_revision: str | None = "0046"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "study_rooms",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "owner_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("name", sa.String(60), nullable=False),
        sa.Column("invite_hash", sa.String(64), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("closed_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_study_rooms_owner_id", "study_rooms", ["owner_id"])
    op.create_index("ix_study_rooms_token_hash", "study_rooms", ["invite_hash"], unique=True)
    op.create_table(
        "study_room_members",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "room_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("study_rooms.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("role", sa.String(8), nullable=False),
        sa.Column("joined_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("last_seen_at", sa.DateTime(timezone=True), nullable=True),
        sa.UniqueConstraint("room_id", "user_id", name="uq_study_room_members"),
        sa.CheckConstraint("char_length(role) > 0", name="ck_study_room_members_role"),
    )
    op.create_index("ix_study_room_members_user_id", "study_room_members", ["user_id"])


def downgrade() -> None:
    op.drop_index("ix_study_room_members_user_id", table_name="study_room_members")
    op.drop_table("study_room_members")
    op.drop_index("ix_study_rooms_token_hash", table_name="study_rooms")
    op.drop_index("ix_study_rooms_owner_id", table_name="study_rooms")
    op.drop_table("study_rooms")
