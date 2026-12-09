"""Applies the sleep-aware first review to a card's first schedule."""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.intelligence.learner_model.data.repository import OnboardingRepository
from app.intelligence.practice.core.sleep_spacing import sleep_aware_due


async def adjust_first_due(
    db: AsyncSession,
    user_id: uuid.UUID,
    learned_at: datetime,
    proposed_due: datetime,
    offset_minutes: int,
) -> datetime:
    """The learner's preferred start hour (from onboarding) is their usual waking hour, if set."""
    goal = await OnboardingRepository(db).goal(user_id)
    wake = goal.preferred_start_hour if goal else None
    return sleep_aware_due(learned_at, proposed_due, offset_minutes, wake)
