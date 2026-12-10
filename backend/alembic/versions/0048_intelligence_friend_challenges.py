"""intelligence friend challenges

Three-question challenges copied from the sender's quizzes (hashed token), and each friend's score.

Revision ID: 0048
Revises: 0047
Create Date: 2026-12-10

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0048"
down_revision: str | None = "0047"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "friend_challenges",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "owner_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("token_hash", sa.String(64), nullable=False),
        sa.Column("questions", postgresql.JSONB(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_friend_challenges_owner_id", "friend_challenges", ["owner_id"])
    op.create_index(
        "ix_friend_challenges_token_hash", "friend_challenges", ["token_hash"], unique=True
    )
    op.create_table(
        "friend_challenge_results",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "challenge_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("friend_challenges.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("correct", sa.Integer(), nullable=False),
        sa.Column("total", sa.Integer(), nullable=False),
        sa.Column("taken_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("challenge_id", "user_id", name="uq_challenge_results"),
    )
    op.create_index("ix_friend_challenge_results_user_id", "friend_challenge_results", ["user_id"])


def downgrade() -> None:
    op.drop_index("ix_friend_challenge_results_user_id", table_name="friend_challenge_results")
    op.drop_table("friend_challenge_results")
    op.drop_index("ix_friend_challenges_token_hash", table_name="friend_challenges")
    op.drop_index("ix_friend_challenges_owner_id", table_name="friend_challenges")
    op.drop_table("friend_challenges")
