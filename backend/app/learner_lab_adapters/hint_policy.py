"""B5: how much help the tutor should give right now ("try first").

Returns a hint level (ask to try, nudge, hint, worked step, full answer) and a one-line instruction
the tutor prompt can include. The caller describes the situation; mastery and study habits come from
the learner's own data. Exam mode and an explicit demand for the answer are respected. Nothing is
stored, and this never decides what the learner is *allowed* to see: permissions stay in code."""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.learner_lab.contracts import Params
from app.learner_lab.try_first import Situation, decide, render_instruction
from app.learner_lab_adapters.errors import LearnerEventTargetNotFoundError, LearnerLabDisabledError
from app.learner_lab_adapters.repository import LearnerEventRepository
from app.learner_lab_adapters.service import LearnerEventService


async def hint_policy(
    db: AsyncSession,
    user_id: uuid.UUID,
    *,
    concept_id: uuid.UUID | None,
    attempts_this_question: int,
    seconds_since_question: float,
    hints_already: int,
    is_exam_mode: bool,
    learner_asked_for_answer: bool,
    is_doubt_popup: bool,
) -> dict[str, Any]:
    if not get_settings().learner_lab_enabled:
        raise LearnerLabDisabledError
    mastery: float | None = None
    confidence = 0.0
    if concept_id is not None:
        repo = LearnerEventRepository(db)
        if not await repo.owns_concept(user_id, concept_id):
            raise LearnerEventTargetNotFoundError
        mastery, confidence = await repo.concept_mastery(user_id, concept_id)
    profile, _, _ = await LearnerEventService(db).lab_profile(user_id)
    decision = decide(
        Situation(
            concept_mastery=mastery,
            concept_confidence=confidence,
            attempts_this_question=attempts_this_question,
            seconds_since_question=seconds_since_question,
            hints_already=hints_already,
            is_exam_mode=is_exam_mode,
            learner_asked_for_answer=learner_asked_for_answer,
            is_doubt_popup=is_doubt_popup,
        ),
        profile,
        Params(),
    )
    return {
        "level": int(decision.level),
        "level_name": decision.level.name.lower(),
        "reason": decision.reason,
        "allow_skip": decision.allow_skip,
        "instruction": render_instruction(decision),
    }
