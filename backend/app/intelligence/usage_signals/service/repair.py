"""Records re-asks in the doubt popup and summarises which explanation styles needed them."""

from __future__ import annotations

import uuid
from collections import Counter
from datetime import timedelta
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.intelligence.learner_lab.data.repository import LearnerEventRepository
from app.intelligence.shared.clock import now_utc
from app.intelligence.usage_signals.core.repair_signal import summarise
from app.intelligence.usage_signals.service.recorder import UsageEvent, record_usage_event

REPAIR_WINDOW_MINUTES = 10  # a follow-up this soon after a doubt counts as a re-ask
DAYS = 90  # how far back style counts are read
MAX_EVENTS = 3000


async def note_follow_up(db: AsyncSession, user_id: uuid.UUID) -> None:
    """Call when a doubt arrives that continues an earlier one. Records a `repair` for the style of
    the doubt that came before. Never raises (it goes through the shared recorder)."""
    try:
        now = now_utc()
        rows = await LearnerEventRepository(db).load(
            user_id, now - timedelta(minutes=REPAIR_WINDOW_MINUTES), 50
        )
    except Exception:
        await db.rollback()
        return
    doubts = [r for r in rows if r.kind == "doubt"]
    style = ((doubts[-1].meta or {}).get("style") if doubts else None) or None
    if style:
        await record_usage_event(
            db, user_id, UsageEvent(kind="repair", source="doubt_popup", meta={"style": style})
        )


async def styles(db: AsyncSession, user_id: uuid.UUID) -> dict[str, Any]:
    rows = await LearnerEventRepository(db).load(
        user_id, now_utc() - timedelta(days=DAYS), MAX_EVENTS
    )
    uses: Counter[str] = Counter()
    repairs: Counter[str] = Counter()
    for r in rows:
        style = (r.meta or {}).get("style")
        if not style:
            continue
        if r.kind == "doubt":
            uses[style] += 1
        elif r.kind == "repair":
            repairs[style] += 1
    s = summarise(uses, repairs)
    return {
        "preferred": s.preferred,
        "basis": s.basis,
        "styles": [
            {
                "style": x.style,
                "uses": x.uses,
                "repairs": x.repairs,
                "repair_rate": round(x.repair_rate, 3),
            }
            for x in s.styles
        ],
    }
