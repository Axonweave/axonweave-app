"""Chunk-size advice from the learner's own focus spans."""

from __future__ import annotations

import uuid
from datetime import timedelta
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.intelligence.learner_lab.data.repository import LearnerEventRepository
from app.intelligence.shared.clock import now_utc
from app.intelligence.usage_signals.core.attention import Mark, advise

DAYS = 30  # how far back focus spans are read
MAX_EVENTS = 2000


async def advice(db: AsyncSession, user_id: uuid.UUID) -> dict[str, Any]:
    rows = await LearnerEventRepository(db).load(
        user_id, now_utc() - timedelta(days=DAYS), MAX_EVENTS
    )
    a = advise(
        [Mark(r.kind, r.created_at) for r in rows if r.kind in ("session_start", "session_end")]
    )
    return {
        "chunk_minutes": a.chunk_minutes,
        "break_after_minutes": a.break_after_minutes,
        "basis": a.basis,
        "spans": a.spans,
    }
