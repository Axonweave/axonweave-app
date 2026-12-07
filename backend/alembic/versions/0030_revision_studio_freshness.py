"""revision studio freshness

Per-note "changed" and "opened" timestamps and a per-learner, per-subject visit record, so the
studio can show what is new since the learner last looked.

Revision ID: 0030
Revises: 0029
Create Date: 2026-12-07

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0030"
down_revision: str | None = "0029"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "revision_notes",
        sa.Column(
            "content_updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
    )
    op.add_column("revision_notes", sa.Column("seen_at", sa.DateTime(timezone=True), nullable=True))
    op.create_table(
        "revision_studio_visits",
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
        sa.Column(
            "first_visit_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.Column(
            "last_visit_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.UniqueConstraint("user_id", "subject_id", name="uq_revision_visits_user_subject"),
    )


def downgrade() -> None:
    op.drop_table("revision_studio_visits")
    op.drop_column("revision_notes", "seen_at")
    op.drop_column("revision_notes", "content_updated_at")
