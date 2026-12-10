"""Tables of the graph_learning module."""

import uuid

from sqlalchemy import (
    CheckConstraint,
    ForeignKey,
    ForeignKeyConstraint,
    String,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class LearnerLinkChoice(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """One learner's decision about one link on their own map. The extracted graph is untouched."""

    __tablename__ = "learner_link_choices"
    __table_args__ = (
        ForeignKeyConstraint(
            ["source_node_id", "user_id"],
            ["knowledge_nodes.id", "knowledge_nodes.user_id"],
            ondelete="CASCADE",
            name="fk_learner_link_choices_source_owner",
        ),
        ForeignKeyConstraint(
            ["target_node_id", "user_id"],
            ["knowledge_nodes.id", "knowledge_nodes.user_id"],
            ondelete="CASCADE",
            name="fk_learner_link_choices_target_owner",
        ),
        UniqueConstraint(
            "user_id",
            "source_node_id",
            "target_node_id",
            "relationship_type",
            name="uq_learner_link_choices_link",
        ),
        CheckConstraint("source_node_id <> target_node_id", name="ck_learner_link_choices_self"),
        CheckConstraint(
            "action IN ('accept', 'reject', 'add')", name="ck_learner_link_choices_action"
        ),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    source_node_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    target_node_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    relationship_type: Mapped[str] = mapped_column(String(24), nullable=False)
    action: Mapped[str] = mapped_column(String(8), nullable=False)
    label: Mapped[str | None] = mapped_column(String(120), nullable=True)
