"""intelligence usage signals events

Learner events get a `meta` column (ids, counts and short tokens only) and lose the fixed kind and
source checks: the allowed kinds now come from the signal registry in code. user_preferences gets
the list of signals a learner switched off.

Revision ID: 0032
Revises: 0031
Create Date: 2026-12-09

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0032"
down_revision: str | None = "0031"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

KINDS = (
    "'answer', 'recall', 'doubt', 'hint_request', 'session_start', 'session_end', 'revision_open'"
)
SOURCES = "'quiz', 'flashcard', 'tutor', 'revision_studio', 'doubt_popup'"


def upgrade() -> None:
    op.add_column("learner_events", sa.Column("meta", postgresql.JSONB(), nullable=True))
    op.drop_constraint("ck_learner_events_kind", "learner_events", type_="check")
    op.drop_constraint("ck_learner_events_source", "learner_events", type_="check")
    op.add_column(
        "user_preferences",
        sa.Column(
            "signals_off",
            postgresql.JSONB(),
            nullable=False,
            server_default=sa.text("'[]'::jsonb"),
        ),
    )


def downgrade() -> None:
    op.drop_column("user_preferences", "signals_off")
    op.execute(
        "DELETE FROM learner_events WHERE kind NOT IN ("  # noqa: S608 (file constants only)
        + KINDS
        + ") OR source NOT IN ("
        + SOURCES
        + ")"
    )
    op.create_check_constraint(
        "ck_learner_events_source", "learner_events", f"source IN ({SOURCES})"
    )
    op.create_check_constraint("ck_learner_events_kind", "learner_events", f"kind IN ({KINDS})")
    op.drop_column("learner_events", "meta")
