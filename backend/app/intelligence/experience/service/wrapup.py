"""The wrap-up of the learner's latest session, with the next step from the Today ranking."""

from __future__ import annotations

import uuid
from datetime import timedelta
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.intelligence.experience.core.session_wrapup import Ev, summarise
from app.intelligence.experience.service import today
from app.intelligence.learner_lab.data.repository import LearnerEventRepository
from app.intelligence.shared.clock import now_utc
from app.models.knowledge import KnowledgeNode
from app.models.user import User

LOOKBACK_HOURS = 12
MAX_EVENTS = 1000


async def view(db: AsyncSession, user: User) -> dict[str, Any]:
    now = now_utc()
    rows = await LearnerEventRepository(db).load(
        user.id, now - timedelta(hours=LOOKBACK_HOURS), MAX_EVENTS
    )
    w = summarise(
        [
            Ev(r.kind, r.created_at, r.correct, str(r.concept_id) if r.concept_id else None)
            for r in rows
        ],
        now,
    )
    if w is None:
        return {"summary": None, "next": None}
    name = None
    if w.strongest_concept:
        name = (
            await db.execute(
                select(KnowledgeNode.name).where(
                    KnowledgeNode.id == uuid.UUID(w.strongest_concept),
                    KnowledgeNode.user_id == user.id,
                )
            )
        ).scalar_one_or_none()
    ranking = await today.view(db, user)
    nxt = ranking["actions"][0] if ranking["actions"] else None
    return {
        "summary": {
            "answered": w.answered,
            "correct": w.correct,
            "doubts": w.doubts,
            "minutes": w.minutes,
            "strongest": name,
            "strongest_streak": w.strongest_streak if name else 0,
        },
        "next": {"title": nxt["title"], "href": nxt["href"], "minutes": nxt["minutes"]}
        if nxt
        else None,
    }
