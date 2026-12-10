"""Connects the try-first hint policy to the tutor: setting, prompt line and link state."""

from __future__ import annotations

import uuid
from datetime import timedelta
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.intelligence.flags import is_enabled
from app.intelligence.learner_lab.core.try_first import Decision, HintLevel, render_instruction
from app.intelligence.learner_lab.data.repository import LearnerEventRepository
from app.intelligence.learner_lab.service.hint_policy import hint_policy
from app.intelligence.learner_model.service.errors import OnboardingInvalidError
from app.intelligence.shared.clock import now_utc
from app.intelligence.tutor_policy.core.hint_ladder import ladder_level
from app.intelligence.tutor_policy.core.try_first_link import (
    DEFAULT_MODE,
    demands_answer,
    needs_link,
    should_apply,
    valid_mode,
)
from app.intelligence.tutor_policy.data.repository import TutorPolicyRepository
from app.intelligence.usage_signals.service.recorder import UsageEvent, record_usage_event

KIND = "hint_level"
RECENT_MINUTES = 30  # hints given this recently count as "already given" for the policy
LINK_MINUTES = 10  # a decision this recent is the one the link refers to
SECONDS_GUESS = 60.0  # the tutor does not know how long the learner has thought; assume a minute


async def mode_for(db: AsyncSession, user_id: uuid.UUID) -> str:
    return await TutorPolicyRepository(db).try_first(user_id) or DEFAULT_MODE


async def set_mode(db: AsyncSession, user_id: uuid.UUID, mode: str) -> str:
    if not valid_mode(mode):
        raise OnboardingInvalidError
    await TutorPolicyRepository(db).set_try_first(user_id, mode)
    await db.commit()
    return mode


async def instruction(
    db: AsyncSession, user_id: uuid.UUID, conversation_id: uuid.UUID, content: str
) -> str | None:
    """The one-line instruction to add to the tutor prompt, or None. Records the level used.
    Call before the generation row is locked: recording commits."""
    mode = await mode_for(db, user_id)
    if mode == "off":
        return None
    prior = await TutorPolicyRepository(db).learner_messages(user_id, conversation_id)
    recent = await LearnerEventRepository(db).load(
        user_id, now_utc() - timedelta(minutes=RECENT_MINUTES), 200
    )
    decision = await hint_policy(
        db,
        user_id,
        concept_id=None,
        attempts_this_question=prior,
        seconds_since_question=SECONDS_GUESS,
        hints_already=sum(1 for r in recent if r.kind == KIND),
        is_exam_mode=False,
        learner_asked_for_answer=demands_answer(content),
        is_doubt_popup=False,
    )
    level = int(decision["level"])
    text = str(decision["instruction"])
    if is_enabled("tutor_policy.hint_ladder", str(user_id)):
        levels = [
            int(r.meta["level"]) for r in recent if r.kind == KIND and r.meta and "level" in r.meta
        ]
        step = ladder_level(levels)
        if step is not None and step > level:
            level = step
            text = render_instruction(Decision(HintLevel(level), "ladder", True))
    await record_usage_event(
        db, user_id, UsageEvent(kind=KIND, source="tutor", meta={"level": level})
    )
    if not should_apply(mode, level):
        return None
    return text


async def state(db: AsyncSession, user_id: uuid.UUID) -> dict[str, Any]:
    """The setting, and the level of the latest decision (for the "Show me the answer" link)."""
    mode = await mode_for(db, user_id)
    rows = await LearnerEventRepository(db).load(
        user_id, now_utc() - timedelta(minutes=LINK_MINUTES), 50
    )
    levels = [int(r.meta["level"]) for r in rows if r.kind == KIND and r.meta and "level" in r.meta]
    level = levels[-1] if levels else None
    return {
        "mode": mode,
        "last_level": level,
        "show_answer_link": mode != "off" and needs_link(level),
    }
