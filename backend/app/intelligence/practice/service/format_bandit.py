"""Builds format trials from the learner's own events and suggests a format."""

from __future__ import annotations

import uuid
from datetime import timedelta
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.intelligence.learner_lab.data.repository import LearnerEventRepository
from app.intelligence.practice.core.format_bandit import FORMATS, Trial, suggest
from app.intelligence.shared.clock import now_utc

DAYS = 90
MAX_EVENTS = 5000
GAP = timedelta(minutes=30)  # a new session of a format starts after this much quiet
REWARD_FROM = timedelta(hours=12)  # later answers count from this long after the session
REWARD_TO = timedelta(hours=72)


async def view(db: AsyncSession, user_id: uuid.UUID) -> dict[str, Any]:
    now = now_utc()
    rows = await LearnerEventRepository(db).load(user_id, now - timedelta(days=DAYS), MAX_EVENTS)
    answers = [
        (r.created_at, bool(r.correct))
        for r in rows
        if r.kind in ("answer", "recall") and r.correct is not None
    ]
    sessions: list[tuple[Any, str]] = []
    for r in rows:
        mode = (r.meta or {}).get("mode") if r.kind == "study_mode" else None
        if mode in FORMATS and not (
            sessions and sessions[-1][1] == mode and r.created_at - sessions[-1][0] < GAP
        ):
            sessions.append((r.created_at, str(mode)))
    trials: list[Trial] = []
    for at, mode in sessions:
        later = [ok for t, ok in answers if at + REWARD_FROM <= t <= at + REWARD_TO]
        if later:  # a session with no later answers has no reward yet and is not counted
            trials.append(Trial(mode, sum(later) / len(later)))
    s = suggest(trials, f"{user_id}:{now.date().isoformat()}")
    return {"format": s.fmt, "basis": s.basis, "trials": s.trials, "mean_reward": s.mean_reward}
