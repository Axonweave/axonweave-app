"""Shaky concepts from the learner's own answer timings."""

from __future__ import annotations

import uuid
from datetime import timedelta
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.intelligence.learner_lab.data.repository import LearnerEventRepository
from app.intelligence.shared.clock import now_utc
from app.intelligence.usage_signals.core.response_time import Answer, Params, find_shaky
from app.models.knowledge import KnowledgeNode

DAYS = 90  # how far back answers are read
MAX_EVENTS = 5000  # newest events considered
MAX_LATENCY_MS = 600_000  # ignore timings above ten minutes (the learner walked away)


async def shaky_concepts(db: AsyncSession, user_id: uuid.UUID) -> dict[str, Any]:
    params = Params()
    rows = await LearnerEventRepository(db).load(
        user_id, now_utc() - timedelta(days=DAYS), MAX_EVENTS
    )
    answers = [
        Answer(str(r.concept_id), bool(r.correct), r.latency_ms)
        for r in rows
        if r.kind == "answer"
        and r.concept_id is not None
        and r.correct is not None
        and r.latency_ms is not None
        and r.latency_ms <= MAX_LATENCY_MS
    ]
    timings = find_shaky(answers, params)
    ids = [uuid.UUID(t.concept_id) for t in timings]
    names: dict[str, str] = {}
    if ids:
        found = await db.execute(
            select(KnowledgeNode.id, KnowledgeNode.name).where(
                KnowledgeNode.user_id == user_id, KnowledgeNode.id.in_(ids)
            )
        )
        names = {str(i): n for i, n in found.all()}
    return {
        "evidence_weight": params.evidence_weight,
        "concepts": [
            {
                "concept_id": t.concept_id,
                "name": names.get(t.concept_id, ""),
                "answers": t.answers,
                "median_ms": round(t.median_ms),
                "slow_correct": t.slow_correct,
                "correct": t.correct,
                "shaky": t.shaky,
                "basis": t.basis,
            }
            for t in timings
            if t.concept_id in names
        ],
    }
