"""Warm-up cards from the learner's own recent reviews."""

from __future__ import annotations

from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.localtime import day_start_utc, local_date, user_zone
from app.intelligence.experience.core.warmup import Candidate, pick
from app.intelligence.shared.clock import now_utc
from app.models.user import User
from app.modules.revision.service import RevisionService

POOL = 300


async def view(db: AsyncSession, user: User) -> dict[str, Any]:
    service = RevisionService(db, get_settings())
    rows, _, now, *_ = await service.list_cards(
        user, bucket="all", subject_id=None, chapter_id=None, limit=POOL, offset=0
    )
    by_id = {str(r[0].id): r for r in rows}
    cands = [
        Candidate(k, service.retrievability(r[1], now), r[1].last_review_at)
        for k, r in by_id.items()
    ]
    zone = user_zone(user)
    start = day_start_utc(zone, local_date(zone, now_utc()))
    chosen = pick(cands, now_utc(), start)
    return {
        "cards": [
            {"id": by_id[c][0].id, "front": by_id[c][0].front, "back": by_id[c][0].back}
            for c in chosen
        ]
    }
