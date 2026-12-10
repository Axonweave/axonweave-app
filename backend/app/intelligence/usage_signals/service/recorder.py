"""Records usage events for one learner.

Both the browser batch and the server-side hooks end up here. An event is stored only when its
flag is on, the learner has allowed tracking, and its signal is not switched off. Anything else is
dropped silently (it is not an error to be switched off). Meta is cleaned so no free text is
stored."""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from typing import Any

import structlog
from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.rate_limit import get_rate_limiter
from app.intelligence.flags import is_enabled
from app.intelligence.learner_lab.data.models import MAX_HINTS, MAX_LATENCY_MS
from app.intelligence.learner_lab.data.repository import LearnerEventRepository
from app.intelligence.learner_lab.service.errors import LearnerEventTargetNotFoundError
from app.intelligence.shared.consent import get_consent
from app.intelligence.shared.privacy import clean_meta
from app.intelligence.usage_signals import signals as _registry  # noqa: F401  (fills the registry)
from app.intelligence.usage_signals.core.events import LAB_KINDS, spec_for
from app.intelligence.usage_signals.service.errors import (
    UsageEventInvalidError,
    UsageEventsRateLimitedError,
)

logger = structlog.get_logger(__name__)
EVENTS_FLAG = "usage_signals.events"
LAB_FLAG = "learner_lab.event_log"
BATCHES_PER_MINUTE = 30  # browser batches one learner may send per minute


@dataclass(frozen=True)
class UsageEvent:
    kind: str
    source: str
    meta: dict[str, Any] = field(default_factory=dict)
    subject_id: uuid.UUID | None = None
    concept_id: uuid.UUID | None = None
    latency_ms: int | None = None
    correct: bool | None = None
    hints_used: int = 0


def flag_for(kind: str) -> str:
    return LAB_FLAG if kind in LAB_KINDS else EVENTS_FLAG


async def record_events(
    db: AsyncSession, user_id: uuid.UUID, events: list[UsageEvent], *, strict: bool
) -> int:
    """Store the allowed events and return how many were stored. With `strict` (the browser batch)
    an unknown kind or bad meta is a 422; server hooks pass `strict=False` and just skip."""
    consent = await get_consent(db, user_id)
    repo = LearnerEventRepository(db)
    rows: list[dict[str, Any]] = []
    for e in events:
        spec = spec_for(e.kind)
        meta = None if spec is None else clean_meta(spec.meta, e.meta)
        if spec is None or meta is None:
            if strict:
                raise UsageEventInvalidError
            continue
        if not is_enabled(flag_for(e.kind), str(user_id)) or not consent.allows(spec.signal_key):
            continue
        latency = e.latency_ms
        if latency is not None:
            latency = None if latency < 0 else min(latency, MAX_LATENCY_MS)
        rows.append(
            {
                "user_id": user_id,
                "subject_id": e.subject_id,
                "concept_id": e.concept_id,
                "kind": e.kind,
                "source": e.source,
                "correct": e.correct,
                "latency_ms": latency,
                "hints_used": max(0, min(e.hints_used, MAX_HINTS)),
                "meta": meta or None,
            }
        )
    if not rows:
        return 0
    for subject_id in {r["subject_id"] for r in rows if r["subject_id"]}:
        if not await repo.owns_subject(user_id, subject_id):
            raise LearnerEventTargetNotFoundError
    for concept_id in {r["concept_id"] for r in rows if r["concept_id"]}:
        if not await repo.owns_concept(user_id, concept_id):
            raise LearnerEventTargetNotFoundError
    stored = await repo.add_many(rows)
    await db.commit()
    return stored


async def record_batch(db: AsyncSession, user_id: uuid.UUID, events: list[UsageEvent]) -> int:
    try:
        await get_rate_limiter().check(f"usage:events:{user_id}", BATCHES_PER_MINUTE, 60)
    except HTTPException:
        raise UsageEventsRateLimitedError from None
    return await record_events(db, user_id, events, strict=True)


async def record_usage_event(db: AsyncSession, user_id: uuid.UUID, event: UsageEvent) -> None:
    """Server-side hook: records one event and never raises, so it cannot break the caller."""
    try:
        await record_events(db, user_id, [event], strict=False)
    except Exception as exc:  # never break the caller
        await db.rollback()
        logger.warning("usage_event_record_failed", error_type=type(exc).__name__)
