"""Concept-level memory from the learner's flashcard schedule."""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.intelligence.learner_model.core.concept_forgetting import (
    CardMemory,
    ConceptMemory,
    concept_memory,
)
from app.intelligence.learner_model.data.memory_repository import MemoryRepository
from app.intelligence.shared.clock import now_utc
from app.models.knowledge import KnowledgeNode

MAX_CARDS = 5000  # newest-agnostic cap on cards read
MAX_CONCEPTS = 200  # concepts returned


async def memory(db: AsyncSession, user_id: uuid.UUID) -> list[ConceptMemory]:
    rows = await MemoryRepository(db).reviewed_cards(user_id, MAX_CARDS)
    cards = [CardMemory(str(c), s, t, n) for c, s, t, n in rows if isinstance(t, datetime)]
    return concept_memory(cards, now_utc())[:MAX_CONCEPTS]


async def stabilities(db: AsyncSession, user_id: uuid.UUID) -> dict[str, float]:
    """Concept id -> stability in days, for code that wants to replace its default."""
    return {m.concept_id: m.stability_days for m in await memory(db, user_id)}


async def view(db: AsyncSession, user_id: uuid.UUID) -> list[dict[str, object]]:
    found = await memory(db, user_id)
    if not found:
        return []
    rows = await db.execute(
        select(KnowledgeNode.id, KnowledgeNode.name).where(
            KnowledgeNode.user_id == user_id,
            KnowledgeNode.id.in_([uuid.UUID(m.concept_id) for m in found]),
        )
    )
    names = {str(i): n for i, n in rows.all()}
    return [
        {
            "concept_id": m.concept_id,
            "name": names[m.concept_id],
            "stability_days": round(m.stability_days, 1),
            "recall": round(m.recall, 3),
            "cards": m.cards,
        }
        for m in found
        if m.concept_id in names
    ]
