"""Tables of the usage_signals module. Offsets only: the learner's words are never stored."""

import uuid

from sqlalchemy import ForeignKey, Integer, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class DoubtedPassage(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """A character range of a tutor answer the learner used the doubt popup on."""

    __tablename__ = "doubted_passages"
    __table_args__ = (
        UniqueConstraint(
            "user_id", "message_id", "start_offset", "end_offset", name="uq_doubted_passages_range"
        ),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    message_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("messages.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    start_offset: Mapped[int] = mapped_column(Integer, nullable=False)
    end_offset: Mapped[int] = mapped_column(Integer, nullable=False)
