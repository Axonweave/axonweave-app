"""Extra lines the tutor's system prompt gets from the learner-aware policies.

Every line is built by code from a fixed template; no learner text and no model output goes in.
Each policy is behind its own flag, and any failure here is swallowed so the tutor still answers.
Call before the generation row is locked (a policy may record an event, which commits)."""

from __future__ import annotations

import uuid
from collections.abc import Awaitable, Callable

import structlog
from sqlalchemy.ext.asyncio import AsyncSession

from app.intelligence.flags import is_enabled
from app.intelligence.trust.service import experiments
from app.intelligence.tutor_policy.service import (
    explanation_style,
    frustration,
    language_mix,
    reading_level,
    restraint_gate,
    try_first,
)

logger = structlog.get_logger(__name__)


async def extra_prompt(
    db: AsyncSession, user_id: uuid.UUID, conversation_id: uuid.UUID, content: str
) -> str:
    """A string to append to the system prompt ("" when no policy has anything to add)."""
    uid = str(user_id)
    if is_enabled("trust.personal_experiments", uid):
        try:  # put a finished experiment's setting back before it is read
            await experiments.settle(db, user_id)
        except Exception as exc:
            await db.rollback()
            logger.warning("experiment_settle_failed", error_type=type(exc).__name__)
    lines: list[str] = []
    steps: tuple[tuple[str, Callable[[], Awaitable[str | None]]], ...] = (
        (
            "tutor_policy.try_first",
            lambda: try_first.instruction(db, user_id, conversation_id, content),
        ),
        ("tutor_policy.restraint_gate", lambda: restraint_gate.line(db, user_id, content)),
        ("tutor_policy.frustration", lambda: frustration.line(db, user_id)),
        ("tutor_policy.reading_level", lambda: reading_level.line(db, user_id)),
        ("tutor_policy.language_mix", lambda: language_mix.line(db, user_id, conversation_id)),
        ("tutor_policy.explanation_style", lambda: explanation_style.line(db, user_id)),
    )
    for flag, make in steps:
        if not is_enabled(flag, uid):
            continue
        try:
            line = await make()
            if line:
                lines.append(line)
        except Exception as exc:  # the tutor must still answer
            await db.rollback()
            logger.warning("tutor_policy_line_failed", flag=flag, error_type=type(exc).__name__)
    return ("\n\n" + "\n".join(lines)) if lines else ""
