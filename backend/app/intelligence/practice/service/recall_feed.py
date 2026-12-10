"""The learner's own due cards, ordered by forgetting risk and cut to a fixed number."""

from __future__ import annotations

from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.intelligence.practice.core.recall_feed import Candidate, order, size_for
from app.models.user import User
from app.modules.revision.service import RevisionService, material_of

POOL = 200  # due cards looked at before choosing


async def feed(db: AsyncSession, user: User, requested: int | None) -> dict[str, Any]:
    service = RevisionService(db, get_settings())
    rows, total, now, *_ = await service.list_cards(
        user, bucket="due", subject_id=None, chapter_id=None, limit=POOL, offset=0
    )
    by_id = {str(r[0].id): r for r in rows}
    cands = [Candidate(k, service.retrievability(r[1], now)) for k, r in by_id.items()]
    size = size_for(requested)
    chosen = order(cands, size)
    cards = []
    for cid in chosen:
        card, _, material = by_id[cid]
        cards.append(
            {
                "id": card.id,
                "front": card.front,
                "back": card.back,
                "topic": card.topic,
                "material_title": material.title,
                "subject_id": material_of(by_id[cid]).subject_id,
            }
        )
    return {"cards": cards, "total_due": total, "size": size}
