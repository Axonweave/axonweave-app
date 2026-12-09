"""Onboarding answers: read, save, skip. Every answer is optional and editable later."""

from __future__ import annotations

import uuid
from datetime import date
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.intelligence.learner_lab.data.repository import LearnerEventRepository
from app.intelligence.learner_lab.service.errors import LearnerEventTargetNotFoundError
from app.intelligence.learner_model.core.onboarding_goals import (
    days_left,
    valid_exam_date,
    valid_goal,
    valid_hours,
)
from app.intelligence.learner_model.data.repository import OnboardingRepository
from app.intelligence.learner_model.service.errors import OnboardingInvalidError
from app.intelligence.shared.clock import now_utc


async def view(db: AsyncSession, user_id: uuid.UUID) -> dict[str, Any]:
    repo = OnboardingRepository(db)
    goal = await repo.goal(user_id)
    today = now_utc().date()
    return {
        "answered": goal is not None,
        "skipped": goal is not None and goal.skipped_at is not None,
        "goal": goal.goal if goal else None,
        "preferred_start_hour": goal.preferred_start_hour if goal else None,
        "preferred_end_hour": goal.preferred_end_hour if goal else None,
        "exams": [
            {
                "subject_id": sid,
                "subject_name": name,
                "exam_date": exam,
                "days_left": days_left(exam, today),
            }
            for sid, name, exam in await repo.exams(user_id)
        ],
    }


async def save(
    db: AsyncSession, user_id: uuid.UUID, goal: str | None, start: int | None, end: int | None
) -> dict[str, Any]:
    if not valid_goal(goal) or not valid_hours(start, end):
        raise OnboardingInvalidError
    await OnboardingRepository(db).save_goal(user_id, goal, start, end, None)
    await db.commit()
    return await view(db, user_id)


async def skip(db: AsyncSession, user_id: uuid.UUID) -> dict[str, Any]:
    repo = OnboardingRepository(db)
    existing = await repo.goal(user_id)
    await repo.save_goal(
        user_id,
        existing.goal if existing else None,
        existing.preferred_start_hour if existing else None,
        existing.preferred_end_hour if existing else None,
        now_utc(),
    )
    await db.commit()
    return await view(db, user_id)


async def set_exam(
    db: AsyncSession, user_id: uuid.UUID, subject_id: uuid.UUID, exam: date | None
) -> dict[str, Any]:
    if not await LearnerEventRepository(db).owns_subject(user_id, subject_id):
        raise LearnerEventTargetNotFoundError
    repo = OnboardingRepository(db)
    if exam is None:
        await repo.clear_exam(user_id, subject_id)
    else:
        if not valid_exam_date(exam, now_utc().date()):
            raise OnboardingInvalidError
        await repo.set_exam(user_id, subject_id, exam)
    await db.commit()
    return await view(db, user_id)
