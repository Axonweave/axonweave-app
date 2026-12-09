"""One-line, never-failing hooks for the places that already know what the learner did.

`record_study_event` and `record_quiz_attempt` do nothing unless the lab is switched on AND this
learner has allowed tracking. Any failure is swallowed (only the error type is logged) so a problem
here can never break the request that called it. Call them after the main work is committed.
"""

from __future__ import annotations

import uuid

import structlog
from sqlalchemy.ext.asyncio import AsyncSession

from app.intelligence.flags import is_enabled
from app.intelligence.learner_lab.data.models import MAX_LATENCY_MS
from app.intelligence.learner_lab.data.repository import LearnerEventRepository

logger = structlog.get_logger(__name__)
EVENT_LOG_FLAG = "learner_lab.event_log"


async def record_study_event(
    db: AsyncSession,
    user_id: uuid.UUID,
    *,
    kind: str,
    source: str,
    subject_id: uuid.UUID | None = None,
    concept_id: uuid.UUID | None = None,
    correct: bool | None = None,
    latency_ms: int | None = None,
    difficulty: float | None = None,
    hints_used: int = 0,
) -> None:
    if not is_enabled(EVENT_LOG_FLAG, str(user_id)):
        return
    if latency_ms is not None:  # keep a wild client or card timing inside the stored range
        latency_ms = None if latency_ms < 0 else min(latency_ms, MAX_LATENCY_MS)
    try:
        repo = LearnerEventRepository(db)
        enabled, _ = await repo.tracking(user_id)
        if not enabled:
            return
        await repo.add_many(
            [
                {
                    "user_id": user_id,
                    "subject_id": subject_id,
                    "concept_id": concept_id,
                    "kind": kind,
                    "source": source,
                    "correct": correct,
                    "latency_ms": latency_ms,
                    "difficulty": difficulty,
                    "hints_used": hints_used,
                }
            ]
        )
        await db.commit()
    except Exception as exc:  # never break the caller
        await db.rollback()
        logger.warning("learner_event_record_failed", error_type=type(exc).__name__)


async def record_quiz_attempt(db: AsyncSession, user_id: uuid.UUID, attempt_id: uuid.UUID) -> None:
    """One "answer" event per auto-graded question of a submitted quiz attempt."""
    if not is_enabled(EVENT_LOG_FLAG, str(user_id)):
        return
    try:
        repo = LearnerEventRepository(db)
        enabled, _ = await repo.tracking(user_id)
        if not enabled:
            return
        rows = [
            {
                "user_id": user_id,
                "kind": "answer",
                "source": "quiz",
                "correct": bool(a.is_correct),
                "hints_used": 0,
            }
            for a in await repo.quiz_answers(user_id, attempt_id)
        ]
        if rows:
            await repo.add_many(rows)
            await db.commit()
    except Exception as exc:  # never break the caller
        await db.rollback()
        logger.warning("learner_event_record_failed", error_type=type(exc).__name__)
