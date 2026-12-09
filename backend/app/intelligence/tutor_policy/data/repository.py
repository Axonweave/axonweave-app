"""Tutor settings and the read the try-first rule needs. Owner-scoped."""

from __future__ import annotations

import uuid

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.intelligence.tutor_policy.data.models import TutorSettings
from app.models.message import Message


class TutorPolicyRepository:
    def __init__(self, db: AsyncSession) -> None:
        self._db = db

    async def try_first(self, user_id: uuid.UUID) -> str | None:
        return (
            await self._db.execute(
                select(TutorSettings.try_first).where(TutorSettings.user_id == user_id)
            )
        ).scalar_one_or_none()

    async def set_try_first(self, user_id: uuid.UUID, mode: str) -> None:
        stmt = insert(TutorSettings).values(user_id=user_id, try_first=mode)
        await self._db.execute(
            stmt.on_conflict_do_update(index_elements=["user_id"], set_={"try_first": mode})
        )

    async def learner_messages(self, user_id: uuid.UUID, conversation_id: uuid.UUID) -> int:
        """How many messages the learner has already written in this conversation."""
        return int(
            (
                await self._db.execute(
                    select(func.count())
                    .select_from(Message)
                    .where(
                        Message.user_id == user_id,
                        Message.conversation_id == conversation_id,
                        Message.role == "user",
                    )
                )
            ).scalar_one()
        )

    async def recent_questions(self, user_id: uuid.UUID, limit: int) -> list[str]:
        """The learner's own latest tutor questions (read to count words, never kept or logged)."""
        rows = await self._db.execute(
            select(Message.content)
            .where(Message.user_id == user_id, Message.role == "user")
            .order_by(Message.created_at.desc())
            .limit(limit)
        )
        return [c for (c,) in rows.all() if c]
