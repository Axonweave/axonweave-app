"""Today's gentle goal from the learner's own activity days."""

from __future__ import annotations

from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.localtime import local_date, user_zone
from app.intelligence.practice.core.streak_recovery import plan
from app.intelligence.shared.clock import now_utc
from app.models.user import User
from app.repositories.analytics_repository import AnalyticsRepository


async def view(db: AsyncSession, user: User) -> dict[str, Any]:
    zone = user_zone(user)
    dates = await AnalyticsRepository(db).active_dates(user.id, zone.key)
    r = plan(set(dates), local_date(zone, now_utc()))
    return {
        "goal": r.goal,
        "state": r.state,
        "message": r.message,
        "days_since_active": r.days_since_active,
        "rhythm_days": r.rhythm_days,
    }
