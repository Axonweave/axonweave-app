"""Exam-week state for the nearest upcoming exam. Reads only; owner-scoped."""

from __future__ import annotations

import uuid
from collections import defaultdict
from datetime import date, timedelta
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.intelligence.learner_lab.data.repository import LearnerEventRepository
from app.intelligence.learner_model.data.repository import OnboardingRepository
from app.intelligence.planning.core.exam_week_mode import Params, assess
from app.intelligence.shared.clock import now_utc

MAX_EVENTS = 5000


async def view(db: AsyncSession, user_id: uuid.UUID) -> dict[str, Any]:
    p = Params()
    now = now_utc()
    today = now.date()
    upcoming = [e for e in await OnboardingRepository(db).exams(user_id) if e[2] >= today]
    since = now - timedelta(days=p.baseline_days + p.recent_days + 1)
    rows = await LearnerEventRepository(db).load(user_id, since, MAX_EVENTS)
    minutes: dict[date, float] = defaultdict(float)
    for r in rows:
        if r.kind == "session_end" and r.meta and "seconds" in r.meta:
            minutes[r.created_at.date()] += min(float(r.meta["seconds"]), 4 * 3600) / 60.0
    nearest = upcoming[0] if upcoming else None
    result = assess(minutes, nearest[2] if nearest else None, today, p)
    return {
        "active": result.active,
        "reason": result.reason,
        "days_left": result.days_left,
        "suggested_minutes": result.suggested_minutes,
        "message": result.message,
        "subject_id": nearest[0] if nearest else None,
        "subject": nearest[1] if nearest else None,
    }
