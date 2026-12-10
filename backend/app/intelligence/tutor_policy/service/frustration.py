"""Reads the learner's recent events and returns a tutor prompt line when they seem frustrated."""

from __future__ import annotations

import uuid
from datetime import timedelta

from sqlalchemy.ext.asyncio import AsyncSession

from app.intelligence.learner_lab.data.repository import LearnerEventRepository
from app.intelligence.shared.clock import now_utc
from app.intelligence.tutor_policy.core.frustration import Ev, Params, assess, instruction

MAX_EVENTS = 300


async def line(db: AsyncSession, user_id: uuid.UUID) -> str | None:
    now = now_utc()
    p = Params()
    since = now - timedelta(minutes=max(p.window_minutes, p.abandon_minutes))
    rows = await LearnerEventRepository(db).load(user_id, since, MAX_EVENTS)
    events = [Ev(r.kind, r.created_at, r.correct, r.latency_ms) for r in rows]
    return instruction(assess(events, now, p))
