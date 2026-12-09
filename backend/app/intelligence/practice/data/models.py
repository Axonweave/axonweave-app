"""Tables of the practice module."""

import uuid

from sqlalchemy import ForeignKey, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class NoteRewrite(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """A fresh wording of a Revision Studio note in another style. The note itself is untouched."""

    __tablename__ = "note_rewrites"

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    note_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("revision_notes.id", ondelete="CASCADE"), nullable=False
    )
    style: Mapped[str] = mapped_column(String(16), nullable=False)
    body: Mapped[str] = mapped_column(String(90), nullable=False)
