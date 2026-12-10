"""The learner's reading level from their own recent questions (nothing stored)."""

from __future__ import annotations

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.intelligence.tutor_policy.core.reading_level import estimate, instruction
from app.intelligence.tutor_policy.data.repository import TutorPolicyRepository

QUESTIONS = 40


async def line(db: AsyncSession, user_id: uuid.UUID) -> str | None:
    texts = await TutorPolicyRepository(db).recent_questions(user_id, QUESTIONS)
    return instruction(estimate(texts))
