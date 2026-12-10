"""My doubted passages: remember which parts of a tutor answer the learner doubted."""

from __future__ import annotations

import uuid
from typing import Any

import structlog
from sqlalchemy.ext.asyncio import AsyncSession

from app.intelligence.flags import is_enabled
from app.intelligence.shared.consent import get_consent
from app.intelligence.shared.signals import register_cleaner
from app.intelligence.usage_signals.core.doubted_passages import locate, merge
from app.intelligence.usage_signals.data.repository import DoubtedPassageRepository
from app.intelligence.usage_signals.service.recorder import UsageEvent, record_usage_event

logger = structlog.get_logger(__name__)
FLAG = "usage_signals.doubted_passages"
SIGNAL = "usage.doubted_passages"
LIST_LIMIT = 50  # newest doubts shown in "My doubts"
SNIPPET_CHARS = 140  # characters of the answer shown for each doubt


async def record(
    db: AsyncSession, user_id: uuid.UUID, message_id: uuid.UUID, content: str, selected: str
) -> None:
    """Remember the range. Never raises; stores offsets only, never the selected words."""
    if not is_enabled(FLAG, str(user_id)):
        return
    try:
        if not (await get_consent(db, user_id)).allows(SIGNAL):
            return
        span = locate(content, selected)
        if span is None:
            return
        await DoubtedPassageRepository(db).add(user_id, message_id, span[0], span[1])
        await db.commit()
        await record_usage_event(
            db, user_id, UsageEvent(kind="doubted_passage", source="doubt_popup")
        )
    except Exception as exc:  # never break the doubt popup
        await db.rollback()
        logger.warning("doubted_passage_record_failed", error_type=type(exc).__name__)


async def for_message(
    db: AsyncSession, user_id: uuid.UUID, message_id: uuid.UUID
) -> list[dict[str, int]]:
    ranges = merge(await DoubtedPassageRepository(db).for_message(user_id, message_id))
    return [{"start": a, "end": b} for a, b in ranges]


async def my_doubts(db: AsyncSession, user_id: uuid.UUID) -> list[dict[str, Any]]:
    rows = await DoubtedPassageRepository(db).recent(user_id, LIST_LIMIT)
    return [
        {
            "message_id": mid,
            "conversation_id": cid,
            "start": a,
            "end": b,
            "snippet": content[a:b][:SNIPPET_CHARS],
        }
        for mid, cid, a, b, content in rows
    ]


async def _clean(db: AsyncSession, user_id: uuid.UUID) -> int:
    return await DoubtedPassageRepository(db).delete_all(user_id)


register_cleaner(SIGNAL, _clean)
