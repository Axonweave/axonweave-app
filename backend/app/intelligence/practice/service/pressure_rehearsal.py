"""A timed set of the learner's weakest cards; reviews use the normal review path."""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.intelligence.practice.core.pressure_rehearsal import (
    Candidate,
    debrief,
    minutes_for,
    size_for,
    weakest,
)
from app.models.user import User
from app.modules.revision.service import RevisionService

POOL = 300


async def build(
    db: AsyncSession, user: User, minutes: int | None, subject_id: uuid.UUID | None
) -> dict[str, Any]:
    service = RevisionService(db, get_settings())
    rows, _, now, *_ = await service.list_cards(
        user, bucket="all", subject_id=subject_id, chapter_id=None, limit=POOL, offset=0
    )
    by_id = {str(r[0].id): r for r in rows}
    cands = []
    for k, r in by_id.items():
        recall = service.retrievability(r[1], now)
        if recall is not None:  # cards never reviewed have no estimate and are left out
            cands.append(Candidate(k, recall))
    m = minutes_for(minutes)
    chosen = weakest(cands, size_for(m))
    return {
        "minutes": m,
        "seconds_per_card": 45,
        "cards": [
            {"id": by_id[c][0].id, "front": by_id[c][0].front, "back": by_id[c][0].back}
            for c in chosen
        ],
    }


def summary(total: int, got: int, unanswered: int) -> str:
    return debrief(total, got, unanswered)
