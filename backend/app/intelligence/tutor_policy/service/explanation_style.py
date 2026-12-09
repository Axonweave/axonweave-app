"""The learner's usual explanation style, from their own doubt-popup choices."""

from __future__ import annotations

import uuid
from collections import Counter
from datetime import timedelta

from sqlalchemy.ext.asyncio import AsyncSession

from app.intelligence.learner_lab.data.repository import LearnerEventRepository
from app.intelligence.shared.clock import now_utc
from app.intelligence.tutor_policy.core.explanation_style import instruction, preferred
from app.intelligence.usage_signals.service.repair import styles as repair_styles

DAYS = 90
MAX_EVENTS = 5000


async def line(db: AsyncSession, user_id: uuid.UUID) -> str | None:
    rows = await LearnerEventRepository(db).load(
        user_id, now_utc() - timedelta(days=DAYS), MAX_EVENTS
    )
    picks: Counter[str] = Counter()
    for r in rows:
        if r.kind == "doubt" and r.meta and r.meta.get("style"):
            picks[str(r.meta["style"])] += 1
    tie = None
    if len(picks) > 1:
        tie = (await repair_styles(db, user_id)).get("preferred")
    return instruction(preferred(picks, tie))
