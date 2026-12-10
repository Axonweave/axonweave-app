"""Database access for doubted passages, always scoped to the owner."""

from __future__ import annotations

import uuid

from sqlalchemy import delete, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.intelligence.usage_signals.data.models import DoubtedPassage
from app.models.message import Message


class DoubtedPassageRepository:
    def __init__(self, db: AsyncSession) -> None:
        self._db = db

    async def add(self, user_id: uuid.UUID, message_id: uuid.UUID, start: int, end: int) -> None:
        stmt = (
            insert(DoubtedPassage)
            .values(user_id=user_id, message_id=message_id, start_offset=start, end_offset=end)
            .on_conflict_do_nothing(constraint="uq_doubted_passages_range")
        )
        await self._db.execute(stmt)

    async def for_message(self, user_id: uuid.UUID, message_id: uuid.UUID) -> list[tuple[int, int]]:
        rows = await self._db.execute(
            select(DoubtedPassage.start_offset, DoubtedPassage.end_offset).where(
                DoubtedPassage.user_id == user_id, DoubtedPassage.message_id == message_id
            )
        )
        return [(int(a), int(b)) for a, b in rows.all()]

    async def recent(
        self, user_id: uuid.UUID, limit: int
    ) -> list[tuple[uuid.UUID, uuid.UUID, int, int, str]]:
        """(message id, conversation id, start, end, message content) newest first."""
        rows = await self._db.execute(
            select(
                DoubtedPassage.message_id,
                Message.conversation_id,
                DoubtedPassage.start_offset,
                DoubtedPassage.end_offset,
                Message.content,
            )
            .join(Message, Message.id == DoubtedPassage.message_id)
            .where(DoubtedPassage.user_id == user_id, Message.user_id == user_id)
            .order_by(DoubtedPassage.created_at.desc(), DoubtedPassage.id)
            .limit(limit)
        )
        return [(r[0], r[1], int(r[2]), int(r[3]), str(r[4])) for r in rows.all()]

    async def delete_all(self, user_id: uuid.UUID) -> int:
        result = await self._db.execute(
            delete(DoubtedPassage).where(DoubtedPassage.user_id == user_id)
        )
        return int(result.rowcount or 0)
