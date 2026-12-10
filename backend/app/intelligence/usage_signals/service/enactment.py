"""Decides whether to offer a short recall after the learner has only been reading explanations."""

from __future__ import annotations

import uuid
from datetime import timedelta
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.intelligence.learner_lab.data.repository import LearnerEventRepository
from app.intelligence.shared.clock import now_utc
from app.intelligence.usage_signals.core.enactment_gap import OFFER_KIND, Mark, decide
from app.intelligence.usage_signals.service.recorder import UsageEvent, record_usage_event

LOOKBACK_HOURS = 24  # how far back events are read
MAX_EVENTS = 500


async def check(db: AsyncSession, user_id: uuid.UUID) -> dict[str, Any]:
    now = now_utc()
    rows = await LearnerEventRepository(db).load(
        user_id, now - timedelta(hours=LOOKBACK_HOURS), MAX_EVENTS
    )
    decision = decide([Mark(r.kind, r.created_at) for r in rows], now)
    if decision.offer:
        await record_usage_event(db, user_id, UsageEvent(kind=OFFER_KIND, source="app"))
    return {
        "offer": decision.offer,
        "reason": decision.reason,
        # Writing recall questions from the passage needs the AI question generator; until that is
        # connected the offer points the learner at their due flashcards instead.
        "questions_available": False,
    }
