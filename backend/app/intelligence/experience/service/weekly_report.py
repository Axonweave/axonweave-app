"""The weekly report from the learner's own events and mastery. Reads only; in-app only."""

from __future__ import annotations

import uuid
from datetime import timedelta
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.intelligence.experience.core.weekly_report import Ev, build
from app.intelligence.experience.data.repository import ExperienceRepository
from app.intelligence.learner_lab.data.repository import LearnerEventRepository
from app.intelligence.shared.clock import now_utc
from app.intelligence.shared.tz import offset_minutes
from app.models.knowledge import KnowledgeNode

MAX_EVENTS = 5000


async def view(db: AsyncSession, user_id: uuid.UUID) -> dict[str, Any]:
    now = now_utc()
    events = LearnerEventRepository(db)
    rows = await events.load(user_id, now - timedelta(days=14), MAX_EVENTS)
    offset = offset_minutes(await events.timezone(user_id), now)
    mastery = await ExperienceRepository(db).mastery(user_id)
    names: dict[str, str] = {}
    if mastery:
        found = await db.execute(
            select(KnowledgeNode.id, KnowledgeNode.name).where(
                KnowledgeNode.user_id == user_id,
                KnowledgeNode.id.in_([uuid.UUID(c) for c in mastery]),
            )
        )
        names = {str(i): n for i, n in found.all()}
    by_name = {names[c]: m for c, m in mastery.items() if c in names}
    r = build([Ev(x.kind, x.created_at, x.correct) for x in rows], now, offset, by_name)
    return {
        "answers": r.answers,
        "accuracy": r.accuracy,
        "prev_answers": r.prev_answers,
        "prev_accuracy": r.prev_accuracy,
        "days_active": r.days_active,
        "best_hours": list(r.best_hours),
        "strongest": list(r.strongest),
        "weakest": list(r.weakest),
        "changes": list(r.changes),
        "suggestion": r.suggestion,
    }
