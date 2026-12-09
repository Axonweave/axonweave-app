"""Insight cards from the learner's own events, minus the ones they dismissed."""

from __future__ import annotations

import re
import uuid
from datetime import timedelta
from typing import Any
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from sqlalchemy.ext.asyncio import AsyncSession

from app.intelligence.learner_lab.data.repository import LearnerEventRepository
from app.intelligence.learner_model.core.insight_cards import Item, Params, build_insights
from app.intelligence.learner_model.data.insight_repository import InsightRepository
from app.intelligence.shared.clock import now_utc
from app.intelligence.shared.explain import why_for

DAYS = 90  # how far back events are read
MAX_EVENTS = 5000
KEY = re.compile(r"^[a-z]+(:[0-9]{1,2})?$")  # shape of every card key the core produces


def _offset(timezone: str, now: Any) -> int:
    try:
        off = ZoneInfo(timezone).utcoffset(now)
    except (ZoneInfoNotFoundError, ValueError):
        return 0
    return int(off.total_seconds() // 60) if off else 0


async def view(db: AsyncSession, user_id: uuid.UUID) -> list[dict[str, Any]]:
    now = now_utc()
    repo = LearnerEventRepository(db)
    rows = await repo.load(user_id, now - timedelta(days=DAYS), MAX_EVENTS)
    items = [
        Item(
            r.kind,
            r.created_at,
            r.correct,
            str(r.concept_id) if r.concept_id else None,
            r.hints_used,
        )
        for r in rows
    ]
    offset = _offset(await repo.timezone(user_id), now)
    hidden = await InsightRepository(db).dismissed(user_id)
    # Build a few extra so a dismissed card is replaced by the next one.
    cards = [c for c in build_insights(items, offset, Params(max_cards=10)) if c.key not in hidden]
    return [
        {
            "key": c.key,
            "text": c.text,
            "evidence": c.evidence,
            "why": why_for(
                str(user_id),
                "generic",
                {"reason": f"it is based on {c.count} of your last {c.total} actions"},
            ),
        }
        for c in cards[: Params().max_cards]
    ]


async def dismiss(db: AsyncSession, user_id: uuid.UUID, key: str) -> None:
    if KEY.match(key):
        await InsightRepository(db).dismiss(user_id, key)
        await db.commit()
