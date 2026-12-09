"""Extra lines the tutor's system prompt gets from the learner-aware policies.

Every line is built by code from a fixed template; no learner text and no model output goes in.
Each policy is behind its own flag, and any failure here is swallowed so the tutor still answers.
Call before the generation row is locked (a policy may record an event, which commits)."""

from __future__ import annotations

import uuid

import structlog
from sqlalchemy.ext.asyncio import AsyncSession

from app.intelligence.flags import is_enabled
from app.intelligence.tutor_policy.service import try_first

logger = structlog.get_logger(__name__)


async def extra_prompt(
    db: AsyncSession, user_id: uuid.UUID, conversation_id: uuid.UUID, content: str
) -> str:
    """A string to append to the system prompt ("" when no policy has anything to add)."""
    lines: list[str] = []
    uid = str(user_id)
    try:
        if is_enabled("tutor_policy.try_first", uid):
            line = await try_first.instruction(db, user_id, conversation_id, content)
            if line:
                lines.append(line)
    except Exception as exc:  # the tutor must still answer
        await db.rollback()
        logger.warning("tutor_policy_try_first_failed", error_type=type(exc).__name__)
    return ("\n\n" + "\n".join(lines)) if lines else ""
