"""B7: what the reminder scheduler would decide now, as a preview.

Nothing is sent: the app has no reminder delivery, no reminder opt-in and no record of past
reminders, so the history is empty and the learner is treated as opted in just to show the
decision. The decision uses the learner's own study habit (from their recorded events) and
their own due cards."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta
from typing import Any
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.learner_lab.contracts import Params
from app.learner_lab.nudges import DueSummary, best_window, compose_text, should_send
from app.learner_lab_adapters.errors import LearnerLabDisabledError
from app.learner_lab_adapters.repository import LearnerEventRepository
from app.learner_lab_adapters.service import LearnerEventService
from app.repositories.revision_repository import RevisionRepository

MINUTES_PER_CARD = 0.5  # rough review time used only for the preview text


async def nudge_preview(db: AsyncSession, user_id: uuid.UUID) -> dict[str, Any]:
    if not get_settings().learner_lab_enabled:
        raise LearnerLabDisabledError
    params = Params()
    now = datetime.now(UTC)
    timezone = await LearnerEventRepository(db).timezone(user_id)
    try:
        local_now = now.astimezone(ZoneInfo(timezone))
    except ZoneInfoNotFoundError:
        local_now = now
    counts = await RevisionRepository(db).counts(
        user_id, day_start=now, day_end=now + timedelta(seconds=1), subject_id=None, chapter_id=None
    )
    due = counts["due"]
    profile, _, event_count = await LearnerEventService(db).lab_profile(user_id)
    decision = should_send([], profile, local_now, due, params, opted_in=True)
    window = best_window(profile, local_now, params)
    return {
        "sends_anything": False,
        "would_send_now": decision.send,
        "reason": decision.reason,
        "next_check_at": decision.next_check_at,
        "due_cards": due,
        "usual_window_start_hour": window.start_hour if window else None,
        "events_used": event_count,
        "message": compose_text(DueSummary(due, due * MINUTES_PER_CARD)) if decision.send else None,
    }
