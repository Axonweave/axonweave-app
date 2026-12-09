"""One-line, never-failing hooks for the places that already know what the learner did.

They hand the event to the usage recorder, which stores it only when the flag is on, the
learner has allowed tracking and the signal is not switched off. Any failure is swallowed (only
the error type is logged) so a problem here can never break the request that called it. Call
them after the main work is committed."""

from __future__ import annotations

import uuid
from typing import Any

import structlog
from sqlalchemy.ext.asyncio import AsyncSession

from app.intelligence.learner_lab.data.repository import LearnerEventRepository
from app.intelligence.usage_signals.service.recorder import (
    UsageEvent,
    record_events,
    record_usage_event,
)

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
    hints_used: int = 0,
    meta: dict[str, Any] | None = None,
) -> None:
    await record_usage_event(
        db,
        user_id,
        UsageEvent(
            kind=kind,
            source=source,
            meta=meta or {},
            subject_id=subject_id,
            concept_id=concept_id,
            correct=correct,
            latency_ms=latency_ms,
            hints_used=hints_used,
        ),
    )


async def record_quiz_attempt(db: AsyncSession, user_id: uuid.UUID, attempt_id: uuid.UUID) -> None:
    """One "answer" event per auto-graded question of a submitted quiz attempt."""
    try:
        answers = await LearnerEventRepository(db).quiz_answers(user_id, attempt_id)
        events = [
            UsageEvent(kind="answer", source="quiz", correct=bool(a.is_correct)) for a in answers
        ]
        if events:
            await record_events(db, user_id, events, strict=False)
    except Exception as exc:  # never break the caller
        await db.rollback()
        logger.warning("learner_event_record_failed", error_type=type(exc).__name__)
