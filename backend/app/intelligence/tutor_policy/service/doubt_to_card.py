"""Makes a flashcard from a cleared doubt with the existing flashcard service."""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.orchestration.runtime import AiRuntime
from app.core.rate_limit import get_rate_limiter
from app.intelligence.tutor_policy.core.doubt_to_card import card_text
from app.intelligence.tutor_policy.data.repository import TutorPolicyRepository
from app.intelligence.tutor_policy.service.errors import (
    TutorPolicyInvalidError,
    TutorPolicyNotFoundError,
)
from app.models.flashcard import FlashcardSet
from app.models.study_material import StudyMaterial
from app.models.user import User
from app.modules.study.flashcard_service import FlashcardService
from app.modules.study.service import StudyGenerationService
from app.study.dispatch import get_generation_dispatcher

LIMIT = 50


async def sets(db: AsyncSession, user_id: uuid.UUID) -> list[dict[str, Any]]:
    """The learner's own flashcard sets (id and title only)."""
    rows = await db.execute(
        select(FlashcardSet.id, StudyMaterial.title)
        .join(StudyMaterial, StudyMaterial.id == FlashcardSet.study_material_id)
        .where(FlashcardSet.user_id == user_id, StudyMaterial.user_id == user_id)
        .order_by(FlashcardSet.updated_at.desc())
        .limit(LIMIT)
    )
    return [{"id": i, "title": t} for i, t in rows.all()]


async def make(
    db: AsyncSession,
    runtime: AiRuntime,
    user: User,
    message_id: uuid.UUID,
    set_id: uuid.UUID,
    passage: str,
    explanation: str,
) -> dict[str, Any]:
    if await TutorPolicyRepository(db).assistant_message(user.id, message_id) is None:
        raise TutorPolicyNotFoundError
    text = card_text(passage, explanation)
    if text is None:
        raise TutorPolicyInvalidError
    gen = StudyGenerationService(db, runtime, get_generation_dispatcher(), get_rate_limiter())
    card = await FlashcardService(db, runtime.settings, gen).add_card(
        user,
        set_id,
        {
            "front": text[0],
            "back": text[1],
            "explanation": None,
            "card_type": "basic",
            "difficulty": "medium",
        },
    )
    return {"card_id": card.id, "set_id": set_id}
