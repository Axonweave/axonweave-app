"""Character counts of one tutor conversation, read from the stored messages (never the text)."""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.intelligence.learner_lab.service.errors import LearnerEventTargetNotFoundError
from app.intelligence.practice.core.thinking_ratio import meter
from app.models.conversation import Conversation
from app.models.message import Message


async def view(db: AsyncSession, user_id: uuid.UUID, conversation_id: uuid.UUID) -> dict[str, Any]:
    owned = await db.execute(
        select(Conversation.id).where(
            Conversation.id == conversation_id, Conversation.user_id == user_id
        )
    )
    if owned.first() is None:
        raise LearnerEventTargetNotFoundError
    rows = await db.execute(
        select(Message.role, func.coalesce(func.sum(func.length(Message.content)), 0))
        .where(
            Message.conversation_id == conversation_id,
            Message.user_id == user_id,
            Message.status == "completed",
        )
        .group_by(Message.role)
    )
    chars = {str(r[0]): int(r[1]) for r in rows.all()}
    m = meter(chars.get("user", 0), chars.get("assistant", 0))
    return {
        "learner_chars": m.learner_chars,
        "ai_chars": m.ai_chars,
        "ratio": None if m.ratio is None else round(m.ratio, 3),
        "band": m.band,
    }
