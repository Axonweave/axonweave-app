"""Checks the learner's concepts for a new milestone and returns at most one message a day."""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.localtime import local_date, zone_for
from app.intelligence.experience.core.win_moments import detect, message
from app.intelligence.experience.data.repository import ExperienceRepository
from app.intelligence.learner_lab.data.repository import LearnerEventRepository
from app.intelligence.shared.clock import now_utc


async def check(db: AsyncSession, user_id: uuid.UUID) -> dict[str, Any]:
    repo = ExperienceRepository(db)
    now = now_utc()
    mastery = await repo.mastery(user_id)
    known, last_shown = await repo.milestones(user_id)
    first_look = not known
    zone = zone_for(await LearnerEventRepository(db).timezone(user_id))
    shown_today = last_shown is not None and local_date(zone, last_shown) == local_date(zone, now)
    outcome = detect(mastery, known, first_look, shown_today)
    for row in outcome.rows:
        repo.add(user_id, row.concept_id, row.kind, now, row.shown)
    await db.commit()
    if outcome.win_concept and outcome.win_kind:
        name = await repo.name(user_id, outcome.win_concept)
        if name:
            return {"message": message(outcome.win_kind, name), "kind": outcome.win_kind}
    return {"message": None, "kind": None}
