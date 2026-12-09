"""Calibration of the learner's own confidence taps."""

from __future__ import annotations

import uuid
from datetime import timedelta
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.intelligence.learner_lab.data.repository import LearnerEventRepository
from app.intelligence.learner_model.core.calibration import Obs, calibrate
from app.intelligence.shared.clock import now_utc

DAYS = 90  # how far back answers are read
MAX_EVENTS = 5000


async def observations(db: AsyncSession, user_id: uuid.UUID) -> list[Obs]:
    rows = await LearnerEventRepository(db).load(
        user_id, now_utc() - timedelta(days=DAYS), MAX_EVENTS
    )
    return [
        Obs(str(r.concept_id) if r.concept_id else None, str(r.meta["confidence"]), bool(r.correct))
        for r in rows
        if r.kind in ("answer", "recall")
        and r.correct is not None
        and r.meta
        and "confidence" in r.meta
    ]


async def view(db: AsyncSession, user_id: uuid.UUID) -> dict[str, Any]:
    c = calibrate(await observations(db, user_id))
    return {
        "answers": c.answers,
        "brier": None if c.brier is None else round(c.brier, 3),
        "sure_wrong_rate": c.sure_wrong_rate,
        "unsure_right_rate": c.unsure_right_rate,
        "overconfident": c.overconfident,
        "underconfident": c.underconfident,
        "fewer_direct_answers": c.overconfident,  # the flag the tutor policy reads
        "basis": c.basis,
    }
