"""Per-learner language mix and the subject's key terms for the tutor prompt."""

from __future__ import annotations

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.intelligence.learner_model.service.errors import OnboardingInvalidError
from app.intelligence.tutor_policy.core.language_mix import (
    MIXES,
    clean_terms,
    instruction,
    valid_mix,
)
from app.intelligence.tutor_policy.data.repository import TutorPolicyRepository

DEFAULT = "english"


async def get_mix(db: AsyncSession, user_id: uuid.UUID) -> str:
    return await TutorPolicyRepository(db).language_mix(user_id) or DEFAULT


async def set_mix(db: AsyncSession, user_id: uuid.UUID, mix: str) -> str:
    if not valid_mix(mix):
        raise OnboardingInvalidError
    await TutorPolicyRepository(db).set_language_mix(user_id, mix)
    await db.commit()
    return mix


def options() -> list[str]:
    return list(MIXES)


async def line(db: AsyncSession, user_id: uuid.UUID, conversation_id: uuid.UUID) -> str | None:
    mix = await get_mix(db, user_id)
    if not MIXES.get(mix):
        return None
    names = await TutorPolicyRepository(db).subject_terms(user_id, conversation_id, 30)
    return instruction(mix, clean_terms(names))
