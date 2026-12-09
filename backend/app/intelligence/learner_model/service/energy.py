"""The learner's optional energy tap: one number per session, never required."""

from __future__ import annotations

import uuid
from datetime import timedelta
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.intelligence.learner_lab.data.repository import LearnerEventRepository
from app.intelligence.learner_model.core.energy_checkin import Params, advise, valid_level
from app.intelligence.learner_model.service.errors import OnboardingInvalidError
from app.intelligence.shared.clock import now_utc
from app.intelligence.usage_signals.service.recorder import UsageEvent, record_events

KIND = "energy_checkin"


async def current(db: AsyncSession, user_id: uuid.UUID) -> dict[str, Any]:
    p = Params()
    rows = await LearnerEventRepository(db).load(
        user_id, now_utc() - timedelta(hours=p.max_age_hours), 200
    )
    taps = [r for r in rows if r.kind == KIND and r.meta and "level" in r.meta]
    level = int(taps[-1].meta["level"]) if taps else None  # type: ignore[index]
    a = advise(level, p)
    return {"level": a.level, "minutes_factor": a.minutes_factor, "ease": a.ease}


async def record(db: AsyncSession, user_id: uuid.UUID, level: int) -> dict[str, Any]:
    if not valid_level(level):
        raise OnboardingInvalidError
    await record_events(
        db, user_id, [UsageEvent(kind=KIND, source="app", meta={"level": level})], strict=False
    )
    return await current(db, user_id)
