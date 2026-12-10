"""Gathers the learner's own candidate actions and ranks them for the Today screen. Reads only."""

from __future__ import annotations

from datetime import timedelta
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.intelligence.experience.core.today_screen import (
    Action,
    Params,
    due_action,
    exam_value,
    rank,
    weak_value,
)
from app.intelligence.flags import is_enabled
from app.intelligence.learner_lab.data.repository import LearnerEventRepository
from app.intelligence.learner_lab.service.revision_plan import revision_plan
from app.intelligence.learner_model.data.repository import OnboardingRepository
from app.intelligence.learner_model.service import insights
from app.intelligence.planning.service.readiness import subject_forecast
from app.intelligence.shared.clock import now_utc
from app.intelligence.shared.explain import why_for
from app.models.user import User
from app.modules.revision.service import RevisionService

RESUME_PAGES = {"revision-studio", "revision", "ai-tutor", "knowledge", "documents", "study"}
RESUME_LABEL = {
    "revision-studio": "Revision Studio",
    "revision": "Revision",
    "ai-tutor": "AI Tutor",
    "knowledge": "Knowledge map",
    "documents": "Documents",
    "study": "Study materials",
}


async def view(db: AsyncSession, user: User) -> dict[str, Any]:
    p = Params()
    uid = str(user.id)
    now = now_utc()
    today = now.date()
    actions: list[Action] = []
    exams = [e for e in await OnboardingRepository(db).exams(user.id) if e[2] >= today]
    nearest = exams[0] if exams else None
    exam_days = (nearest[2] - today).days if nearest else None

    summary = await RevisionService(db, get_settings()).summary(
        user, subject_id=None, chapter_id=None
    )
    due = int(summary["due_today"])
    if due > 0:
        minutes, value = due_action(due, exam_days, p)
        actions.append(
            Action(
                "due",
                f"Review {min(due, p.due_cap)} due cards",
                "/revision",
                minutes,
                value,
                why_for(uid, "due_cards", {"count": due, "exam_days": exam_days}),
            )
        )
    if nearest is not None and is_enabled("planning.readiness_forecast", uid):
        f = await subject_forecast(db, user.id, nearest[0], nearest[2], today)
        if f is not None and f.topics_to_fix > 0:
            actions.append(
                Action(
                    "exam",
                    f"{nearest[1]}: study {f.target_topics_per_day} topic"
                    f"{'' if f.target_topics_per_day == 1 else 's'} for your exam",
                    "/revision-studio",
                    max(5, f.target_minutes_per_day),
                    exam_value(f.days_left, p),
                    why_for(
                        uid,
                        "generic",
                        {"reason": f"your {nearest[1]} exam is in {f.days_left} days"},
                    ),
                )
            )
    if nearest is not None:
        plan = await revision_plan(db, user.id, nearest[0], 15)
        if plan["items"]:
            top = plan["items"][0]
            actions.append(
                Action(
                    "weak",
                    f"Revise {top['name']}",
                    "/revision-studio",
                    max(2, round(top["minutes"])),
                    weak_value(top["predicted_recall"], p),
                    top.get("why"),
                )
            )
    recent = await LearnerEventRepository(db).load(user.id, now - timedelta(days=2), 200)
    pages = [
        str(r.meta["page"])
        for r in recent
        if r.kind == "page_open" and r.meta and r.meta.get("page") in RESUME_PAGES
    ]
    if pages:
        actions.append(
            Action(
                "resume",
                f"Pick up where you left off: {RESUME_LABEL[pages[-1]]}",
                f"/{pages[-1]}",
                p.resume_minutes,
                p.resume_value,
                why_for(uid, "generic", {"reason": "you were there recently"}),
            )
        )
    if is_enabled("learner_model.insight_cards", uid):
        cards = await insights.view(db, user.id)
        if cards:
            actions.append(
                Action(
                    "insight",
                    cards[0]["text"][:160],
                    "/dashboard",
                    p.insight_minutes,
                    p.insight_value,
                    cards[0].get("why"),
                )
            )
    return {
        "actions": [
            {
                "kind": a.kind,
                "title": a.title,
                "href": a.href,
                "minutes": a.minutes,
                "why": a.why,
            }
            for a in rank(actions, p)
        ],
        "exam_days": exam_days,
        "exam_subject": nearest[1] if nearest else None,
    }
