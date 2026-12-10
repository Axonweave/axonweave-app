"""A gentle restart for a learner who has been away. Reads the learner's own cards and events."""

from __future__ import annotations

from datetime import timedelta
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.intelligence.experience.core.gentle_return import Candidate, Params, applies, plan
from app.intelligence.learner_lab.data.repository import LearnerEventRepository
from app.intelligence.shared.clock import now_utc
from app.models.user import User
from app.modules.revision.service import RevisionService

POOL = 300
LOOKBACK_DAYS = 60


async def view(db: AsyncSession, user: User) -> dict[str, Any]:
    now = now_utc()
    rows = await LearnerEventRepository(db).load(user.id, now - timedelta(days=LOOKBACK_DAYS), 800)
    # The latest activity before the current moment's own session counts as "last time".
    starts = [r.created_at for r in rows if r.kind in ("session_end", "answer", "recall")]
    days_away = (now.date() - max(starts).date()).days if starts else None
    service = RevisionService(db, get_settings())
    rows_cards, total, at, *_ = await service.list_cards(
        user, bucket="overdue", subject_id=None, chapter_id=None, limit=POOL, offset=0
    )
    if not applies(days_away, total, Params()):
        return {
            "applies": False,
            "days_away": days_away,
            "overdue": total,
            "cards": [],
            "remaining": 0,
            "per_day": 0,
        }
    by_id = {str(r[0].id): r for r in rows_cards}
    restart = plan([Candidate(k, service.retrievability(r[1], at)) for k, r in by_id.items()])
    return {
        "applies": True,
        "days_away": days_away,
        "overdue": total,
        "cards": [
            {"id": by_id[c][0].id, "front": by_id[c][0].front, "back": by_id[c][0].back}
            for c in restart.first
        ],
        "remaining": max(0, total - len(restart.first)),
        "per_day": restart.per_day,
    }
