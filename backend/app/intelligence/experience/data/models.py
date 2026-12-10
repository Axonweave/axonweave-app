"""Tables of the experience module."""

import uuid
from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, String, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base, UUIDPrimaryKeyMixin


class ConceptMilestone(UUIDPrimaryKeyMixin, Base):
    """A mastery milestone reached by one of the learner's concepts. Ids and a word only."""

    __tablename__ = "concept_milestones"
    __table_args__ = (
        UniqueConstraint("user_id", "concept_id", "kind", name="uq_concept_milestones_kind"),
        CheckConstraint(
            "kind IN ('weak', 'strong', 'recovered')", name="ck_concept_milestones_kind"
        ),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    concept_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("knowledge_nodes.id", ondelete="CASCADE"), nullable=False
    )
    kind: Mapped[str] = mapped_column(String(10), nullable=False)
    reached_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    shown_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
