"""A weekly plan across the learner's subjects with an upcoming exam. Reads only."""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.intelligence.learner_model.data.repository import OnboardingRepository
from app.intelligence.planning.core.multi_subject_planner import SubjectNeed, plan
from app.intelligence.planning.service.readiness import subject_forecast
from app.intelligence.shared.clock import now_utc

DEFAULT_WEEK_MINUTES = 210  # 30 minutes a day


async def view(
    db: AsyncSession, user_id: uuid.UUID, week_minutes: int = DEFAULT_WEEK_MINUTES
) -> dict[str, Any]:
    today = now_utc().date()
    needs: list[SubjectNeed] = []
    for subject_id, name, exam_date in await OnboardingRepository(db).exams(user_id):
        f = await subject_forecast(db, user_id, subject_id, exam_date, today)
        if f is not None:
            needs.append(SubjectNeed(str(subject_id), name, f.topics, f.topics_to_fix, f.days_left))
    slices = plan(needs, week_minutes)
    return {
        "week_minutes": week_minutes,
        "planned_minutes": sum(s.minutes for s in slices),
        "items": [
            {
                "subject_id": uuid.UUID(s.subject_id),
                "subject": s.name,
                "minutes": s.minutes,
                "topics": s.topics,
                "days_left": s.days_left,
            }
            for s in slices
        ],
    }
