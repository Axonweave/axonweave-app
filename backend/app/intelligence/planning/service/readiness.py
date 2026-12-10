"""Readiness forecast per subject that has an exam date. Reads only; owner-scoped."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, time
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.intelligence.learner_lab.core.contracts import Params as LabParams
from app.intelligence.learner_lab.core.mastery_rb2 import rb2
from app.intelligence.learner_lab.service.graph import load_subject_graph
from app.intelligence.learner_model.data.repository import OnboardingRepository
from app.intelligence.planning.core.readiness_forecast import forecast
from app.intelligence.shared.clock import now_utc


async def subject_forecast(
    db: AsyncSession, user_id: uuid.UUID, subject_id: uuid.UUID, exam_date: Any, today: Any
) -> Any:
    params = LabParams()
    graph = await load_subject_graph(db, user_id, subject_id, params)
    practised = {c: s for c, s in graph.current.items() if s.last_seen is not None}
    exam_at = datetime.combine(exam_date, time(9, 0), tzinfo=UTC)
    at_exam, _ = rb2(practised, [], exam_at, params)  # forgetting only, up to exam day
    return forecast(len(graph.names), {c: s.mastery for c, s in at_exam.items()}, exam_date, today)


async def view(db: AsyncSession, user_id: uuid.UUID) -> list[dict[str, Any]]:
    today = now_utc().date()
    out: list[dict[str, Any]] = []
    for subject_id, name, exam_date in await OnboardingRepository(db).exams(user_id):
        f = await subject_forecast(db, user_id, subject_id, exam_date, today)
        if f is None:
            continue
        out.append(
            {
                "subject_id": subject_id,
                "subject": name,
                "exam_date": exam_date,
                "days_left": f.days_left,
                "topics": f.topics,
                "practised": f.practised,
                "ready_low": f.ready_low,
                "ready_high": f.ready_high,
                "topics_to_fix": f.topics_to_fix,
                "target_topics_per_day": f.target_topics_per_day,
                "target_minutes_per_day": f.target_minutes_per_day,
                "feasible": f.feasible,
            }
        )
    return out
