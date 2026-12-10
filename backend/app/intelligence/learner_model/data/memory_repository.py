"""Reads reviewed flashcards with the concept each is confirmed to belong to. Owner-scoped."""

from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.learner import KnowledgeConceptLink
from app.models.revision import FlashcardScheduling


class MemoryRepository:
    def __init__(self, db: AsyncSession) -> None:
        self._db = db

    async def reviewed_cards(
        self, user_id: uuid.UUID, limit: int
    ) -> list[tuple[uuid.UUID, float, object, int]]:
        """(concept id, stability, last review time, repetitions) for each reviewed, active card."""
        rows = await self._db.execute(
            select(
                KnowledgeConceptLink.knowledge_node_id,
                FlashcardScheduling.stability,
                FlashcardScheduling.last_review_at,
                FlashcardScheduling.repetitions,
            )
            .join(
                KnowledgeConceptLink,
                (KnowledgeConceptLink.source_id == FlashcardScheduling.flashcard_id)
                & (KnowledgeConceptLink.source_type == "flashcard")
                & (KnowledgeConceptLink.status == "confirmed")
                & (KnowledgeConceptLink.user_id == FlashcardScheduling.user_id),
            )
            .where(
                FlashcardScheduling.user_id == user_id,
                FlashcardScheduling.suspended.is_(False),
                FlashcardScheduling.stability.is_not(None),
                FlashcardScheduling.last_review_at.is_not(None),
            )
            .limit(limit)
        )
        return [(r[0], float(r[1]), r[2], int(r[3])) for r in rows.all()]
