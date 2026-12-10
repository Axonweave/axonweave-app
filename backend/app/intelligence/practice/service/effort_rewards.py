"""Effort points from the learner's own attempts."""

from __future__ import annotations

import uuid
from datetime import timedelta
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.intelligence.learner_lab.data.repository import LearnerEventRepository
from app.intelligence.practice.core.effort_rewards import Attempt, score
from app.intelligence.shared.clock import now_utc
from app.intelligence.shared.tz import offset_minutes
from app.models.learner import LearnerConceptState

DAYS = 8  # a little over a week, so every local day of the last seven is complete
MAX_EVENTS = 5000


async def view(db: AsyncSession, user_id: uuid.UUID) -> dict[str, Any]:
    now = now_utc()
    repo = LearnerEventRepository(db)
    rows = await repo.load(user_id, now - timedelta(days=DAYS), MAX_EVENTS)
    offset = offset_minutes(await repo.timezone(user_id), now)
    concept_ids = {r.concept_id for r in rows if r.concept_id}
    mastery: dict[str, float] = {}
    if concept_ids:
        found = await db.execute(
            select(
                LearnerConceptState.knowledge_node_id, LearnerConceptState.mastery_estimate
            ).where(
                LearnerConceptState.user_id == user_id,
                LearnerConceptState.knowledge_node_id.in_(concept_ids),
                LearnerConceptState.mastery_estimate.is_not(None),
            )
        )
        mastery = {str(c): float(m) for c, m in found.all()}
    attempts = [
        Attempt(r.kind, r.created_at, str(r.concept_id) if r.concept_id else None) for r in rows
    ]
    local_today = (now + timedelta(minutes=offset)).date()
    r = score(attempts, mastery, local_today, offset)
    return {
        "today": round(r.today, 1),
        "cap": r.cap,
        "capped": r.capped,
        "week": round(r.week, 1),
        "spaced_today": r.spaced_today,
    }
