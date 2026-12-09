"""Learner Lab event log: record, summarise and delete a learner's study events.

The pure lab package turns events into a profile; this service only loads and stores them. Nothing
is recorded unless `LEARNER_LAB_ENABLED` is on and the learner has allowed it, and every endpoint
that is not a plain "is this available" check answers 404 while the lab is off.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.rate_limit import get_rate_limiter
from app.intelligence.flags import is_enabled
from app.intelligence.learner_lab.core.contracts import Event, LearnerProfile, Params
from app.intelligence.learner_lab.core.event_profile import (
    ProfileResult,
    build_profile_detailed,
    summarise_profile,
)
from app.intelligence.learner_lab.data.models import LearnerEvent
from app.intelligence.learner_lab.data.repository import LearnerEventRepository
from app.intelligence.learner_lab.service.errors import (
    LearnerEventsRateLimitedError,
    LearnerEventTargetNotFoundError,
)

EVENT_LOG_FLAG = "learner_lab.event_log"
EVENTS_PER_MINUTE = 20  # batches one learner may send per minute
PROFILE_DAYS = 90  # how far back the profile looks
PROFILE_MAX_EVENTS = 5000  # newest events used for the profile


def to_lab_event(row: LearnerEvent) -> Event:
    """A database row as the lab's `Event`. The learner id is the user id as text."""
    return Event(
        learner_id=str(row.user_id),
        concept_id=str(row.concept_id) if row.concept_id else None,
        kind=row.kind,
        at=row.created_at,
        correct=row.correct,
        latency_ms=row.latency_ms,
        difficulty=row.difficulty,
        hints_used=row.hints_used,
        source=row.source,
    )


def _offset_minutes(timezone: str, now: datetime) -> int:
    try:
        offset = ZoneInfo(timezone).utcoffset(now)
    except (ZoneInfoNotFoundError, ValueError):
        return 0
    return int(offset.total_seconds() // 60) if offset else 0


@dataclass(frozen=True)
class ClientEvent:
    kind: str
    source: str
    subject_id: uuid.UUID | None = None
    concept_id: uuid.UUID | None = None
    latency_ms: int | None = None
    hints_used: int = 0


class LearnerEventService:
    def __init__(self, db: AsyncSession) -> None:
        self._db = db
        self._repo = LearnerEventRepository(db)

    # the learner's switch ────────────────────────────────────────────────────

    async def settings_view(self, user_id: uuid.UUID) -> dict[str, Any]:
        """Always answers, so the app knows whether to show the study-tracking card at all."""
        if not is_enabled(EVENT_LOG_FLAG, str(user_id)):
            return {
                "available": False,
                "tracking_enabled": False,
                "decided": False,
                "event_count": 0,
            }
        enabled, decided_at = await self._repo.tracking(user_id)
        return {
            "available": True,
            "tracking_enabled": enabled,
            "decided": decided_at is not None,
            "event_count": await self._repo.count(user_id),
        }

    async def set_tracking(self, user_id: uuid.UUID, enabled: bool) -> dict[str, Any]:
        await self._repo.set_tracking(user_id, enabled, datetime.now(UTC))
        await self._db.commit()
        return await self.settings_view(user_id)

    # events ──────────────────────────────────────────────────────────────────

    async def record_batch(self, user_id: uuid.UUID, events: list[ClientEvent]) -> int:
        """Store the browser's session marks. Returns how many were stored (0 when the learner has
        not allowed tracking). A subject or concept that is not theirs is a 404."""
        try:
            await get_rate_limiter().check(f"learner:events:{user_id}", EVENTS_PER_MINUTE, 60)
        except HTTPException:
            raise LearnerEventsRateLimitedError from None
        enabled, _ = await self._repo.tracking(user_id)
        if not enabled:
            return 0
        for subject_id in {e.subject_id for e in events if e.subject_id}:
            if not await self._repo.owns_subject(user_id, subject_id):
                raise LearnerEventTargetNotFoundError
        for concept_id in {e.concept_id for e in events if e.concept_id}:
            if not await self._repo.owns_concept(user_id, concept_id):
                raise LearnerEventTargetNotFoundError
        stored = await self._repo.add_many(
            [
                {
                    "user_id": user_id,
                    "subject_id": e.subject_id,
                    "concept_id": e.concept_id,
                    "kind": e.kind,
                    "source": e.source,
                    "latency_ms": e.latency_ms,
                    "hints_used": e.hints_used,
                }
                for e in events
            ]
        )
        await self._db.commit()
        return stored

    async def delete_all(self, user_id: uuid.UUID) -> int:
        deleted = await self._repo.delete_all(user_id)
        await self._db.commit()
        return deleted

    async def load_events(
        self, user_id: uuid.UUID, since: datetime, limit: int = PROFILE_MAX_EVENTS
    ) -> list[Event]:
        return [to_lab_event(r) for r in await self._repo.load(user_id, since, limit)]

    # profile ─────────────────────────────────────────────────────────────────

    async def lab_profile(
        self, user_id: uuid.UUID
    ) -> tuple[LearnerProfile, ProfileResult | None, int]:
        """The lab's profile, how it was built and how many events it used."""
        now = datetime.now(UTC)
        events = await self.load_events(user_id, now - timedelta(days=PROFILE_DAYS))
        offset = _offset_minutes(await self._repo.timezone(user_id), now)
        result = build_profile_detailed(str(user_id), events, now, Params(), offset)
        return result.profile, result, len(events)

    async def profile(self, user_id: uuid.UUID) -> dict[str, Any]:
        enabled, _ = await self._repo.tracking(user_id)
        now = datetime.now(UTC)
        events = await self.load_events(user_id, now - timedelta(days=PROFILE_DAYS))
        if not events:
            return {
                "tracking_enabled": enabled,
                "event_count": 0,
                "summary": "Nothing has been recorded yet.",
                "median_latency_ms": None,
                "hint_rate": None,
                "preferred_session_minutes": None,
                "forgetting_confidence": None,
            }
        offset = _offset_minutes(await self._repo.timezone(user_id), now)
        result = build_profile_detailed(str(user_id), events, now, Params(), offset)
        profile = result.profile
        return {
            "tracking_enabled": enabled,
            "event_count": len(events),
            "summary": summarise_profile(profile),
            "median_latency_ms": round(profile.median_latency_ms),
            "hint_rate": round(profile.hint_rate, 3),
            "preferred_session_minutes": profile.preferred_session_minutes,
            "forgetting_confidence": result.forgetting_confidence,
        }
