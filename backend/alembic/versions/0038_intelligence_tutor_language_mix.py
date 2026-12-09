"""intelligence tutor language mix

Adds the preferred language mix to tutor_settings.

Revision ID: 0038
Revises: 0037
Create Date: 2026-12-09

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0038"
down_revision: str | None = "0037"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("tutor_settings", sa.Column("language_mix", sa.String(24), nullable=True))


def downgrade() -> None:
    op.drop_column("tutor_settings", "language_mix")
