"""The app-open welcome card from the Today ranking and the last session. Reads only."""

from __future__ import annotations

from datetime import timedelta
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.intelligence.experience.core.welcome_card import build
from app.intelligence.experience.service import today
from app.intelligence.learner_lab.data.repository import LearnerEventRepository
from app.intelligence.shared.clock import now_utc
from app.models.user import User

LOOKBACK_DAYS = 30


async def view(db: AsyncSession, user: User) -> dict[str, Any]:
    ranking = await today.view(db, user)
    now = now_utc()
    rows = await LearnerEventRepository(db).load(user.id, now - timedelta(days=LOOKBACK_DAYS), 500)
    starts = [r.created_at for r in rows if r.kind == "session_start"]
    days_away = (now.date() - max(starts).date()).days if starts else None
    w = build(
        [(a["title"], a["href"]) for a in ranking["actions"]],
        ranking["exam_days"],
        ranking["exam_subject"],
        days_away,
    )
    return {"message": w.message if w else None, "href": w.href if w else None}
