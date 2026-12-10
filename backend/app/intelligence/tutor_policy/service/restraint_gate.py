"""Builds the restraint gate's inputs from the learner's own data and records the decision."""

from __future__ import annotations

import uuid
from datetime import timedelta

from sqlalchemy.ext.asyncio import AsyncSession

from app.intelligence.learner_lab.data.repository import LearnerEventRepository
from app.intelligence.learner_model.service.calibration import view as calibration_view
from app.intelligence.shared.clock import now_utc
from app.intelligence.tutor_policy.core.restraint_gate import Inputs, decide, instruction
from app.intelligence.tutor_policy.core.try_first_link import demands_answer
from app.intelligence.usage_signals.core.enactment_gap import Mark
from app.intelligence.usage_signals.core.enactment_gap import decide as enactment_decide
from app.intelligence.usage_signals.service.recorder import UsageEvent, record_usage_event
from app.intelligence.usage_signals.service.repair import styles as repair_styles

KIND = "restraint_decision"
WINDOW_MINUTES = 30
MAX_EVENTS = 300


async def line(db: AsyncSession, user_id: uuid.UUID, content: str) -> str | None:
    now = now_utc()
    rows = await LearnerEventRepository(db).load(
        user_id, now - timedelta(minutes=WINDOW_MINUTES), MAX_EVENTS
    )
    streak = 0
    for r in reversed(
        [r for r in rows if r.kind in ("answer", "recall") and r.correct is not None]
    ):
        if r.correct:
            break
        streak += 1
    marks = [Mark(r.kind, r.created_at) for r in rows]
    cal = await calibration_view(db, user_id)
    repair = await repair_styles(db, user_id)
    gate = decide(
        Inputs(
            asked_for_answer=demands_answer(content),
            message=content,
            hint_requests=sum(1 for r in rows if r.kind == "hint_request"),
            wrong_streak=streak,
            overconfident=bool(cal["overconfident"]),
            enactment_gap=enactment_decide(marks, now).offer,
            repair_prone=repair["basis"] == "history" and bool(repair["preferred"]),
        )
    )
    await record_usage_event(
        db, user_id, UsageEvent(kind=KIND, source="tutor", meta={"decision": gate.decision})
    )
    return instruction(gate)
