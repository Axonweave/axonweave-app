"""Hidden strengths from the learner's own confidence taps."""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.intelligence.learner_model.core.hidden_strength import find_hidden_strengths
from app.intelligence.learner_model.service.calibration import observations
from app.models.knowledge import KnowledgeNode


async def view(db: AsyncSession, user_id: uuid.UUID) -> list[dict[str, Any]]:
    found = find_hidden_strengths(await observations(db, user_id))
    if not found:
        return []
    ids = [uuid.UUID(s.concept_id) for s in found]
    rows = await db.execute(
        select(KnowledgeNode.id, KnowledgeNode.name).where(
            KnowledgeNode.user_id == user_id, KnowledgeNode.id.in_(ids)
        )
    )
    names = {str(i): n for i, n in rows.all()}
    return [
        {
            "concept_id": s.concept_id,
            "name": names[s.concept_id],
            "answers": s.low_confidence_answers,
            "correct": s.correct,
        }
        for s in found
        if s.concept_id in names
    ]
