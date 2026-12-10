"""Tutor settings and the read the try-first rule needs. Owner-scoped."""

from __future__ import annotations

import uuid

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.intelligence.tutor_policy.data.models import DoubtCheck, TutorSettings
from app.models.conversation import Conversation
from app.models.knowledge import KnowledgeNode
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

    async def language_mix(self, user_id: uuid.UUID) -> str | None:
        return (
            await self._db.execute(
                select(TutorSettings.language_mix).where(TutorSettings.user_id == user_id)
            )
        ).scalar_one_or_none()

    async def set_language_mix(self, user_id: uuid.UUID, mix: str) -> None:
        stmt = insert(TutorSettings).values(user_id=user_id, language_mix=mix)
        await self._db.execute(
            stmt.on_conflict_do_update(index_elements=["user_id"], set_={"language_mix": mix})
        )

    async def subject_terms(
        self, user_id: uuid.UUID, conversation_id: uuid.UUID, limit: int
    ) -> list[str]:
        """Names of the learner's own concepts in the conversation's subject (empty if general)."""
        scope = (
            await self._db.execute(
                select(Conversation.scope_type, Conversation.scope_id).where(
                    Conversation.id == conversation_id, Conversation.user_id == user_id
                )
            )
        ).first()
        if scope is None or scope[0] != "subject" or scope[1] is None:
            return []
        rows = await self._db.execute(
            select(KnowledgeNode.name)
            .where(
                KnowledgeNode.user_id == user_id,
                KnowledgeNode.subject_id == scope[1],
                KnowledgeNode.archived_at.is_(None),
            )
            .order_by(KnowledgeNode.name)
            .limit(limit)
        )
        return [n for (n,) in rows.all()]

    async def assistant_message(
        self, user_id: uuid.UUID, message_id: uuid.UUID
    ) -> tuple[str, uuid.UUID] | None:
        """(content, conversation id) of the learner's own assistant message, else None."""
        row = (
            await self._db.execute(
                select(Message.content, Message.conversation_id).where(
                    Message.id == message_id,
                    Message.user_id == user_id,
                    Message.role == "assistant",
                )
            )
        ).first()
        return None if row is None else (row[0], row[1])

    async def subject_of(self, user_id: uuid.UUID, conversation_id: uuid.UUID) -> uuid.UUID | None:
        row = (
            await self._db.execute(
                select(Conversation.scope_type, Conversation.scope_id).where(
                    Conversation.id == conversation_id, Conversation.user_id == user_id
                )
            )
        ).first()
        return row[1] if row and row[0] == "subject" else None

    async def add_check(
        self,
        user_id: uuid.UUID,
        message_id: uuid.UUID,
        question: str,
        options: list[str],
        correct_index: int,
    ) -> DoubtCheck:
        row = DoubtCheck(
            user_id=user_id,
            message_id=message_id,
            question=question,
            options=options,
            correct_index=correct_index,
        )
        self._db.add(row)
        await self._db.flush()
        return row

    async def get_check(self, user_id: uuid.UUID, check_id: uuid.UUID) -> DoubtCheck | None:
        return (
            await self._db.execute(
                select(DoubtCheck).where(DoubtCheck.id == check_id, DoubtCheck.user_id == user_id)
            )
        ).scalar_one_or_none()
