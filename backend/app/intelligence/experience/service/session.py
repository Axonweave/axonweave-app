"""A composed study session for the minutes given. Reads the learner's own data only."""

from __future__ import annotations

from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.intelligence.experience.core.session_composer import compose
from app.intelligence.flags import is_enabled
from app.intelligence.learner_lab.service.revision_plan import revision_plan
from app.intelligence.learner_model.data.repository import OnboardingRepository
from app.intelligence.learner_model.service import energy
from app.intelligence.shared.clock import now_utc
from app.models.user import User
from app.modules.revision.service import RevisionService


async def build(db: AsyncSession, user: User, minutes: int) -> dict[str, Any]:
    uid = str(user.id)
    summary = await RevisionService(db, get_settings()).summary(
        user, subject_id=None, chapter_id=None
    )
    factor = 1.0
    if is_enabled("learner_model.energy_checkin", uid):
        factor = float((await energy.current(db, user.id))["minutes_factor"])
    subject_id = None
    today = now_utc().date()
    exams = [e for e in await OnboardingRepository(db).exams(user.id) if e[2] >= today]
    if exams:
        subject_id = exams[0][0]
    else:
        withdue = [s for s in summary["subjects"] if s.get("subject_id") and s["due"] > 0]
        subject_id = withdue[0]["subject_id"] if withdue else None
    plan_items: list[tuple[str, int]] = []
    if subject_id is not None:
        plan = await revision_plan(db, user.id, subject_id, max(5, minutes // 2))
        plan_items = [(i["name"], round(i["minutes"])) for i in plan["items"]]
    steps = compose(minutes, int(summary["due_today"]), plan_items, int(summary["new"]), factor)
    return {
        "minutes": sum(s.minutes for s in steps),
        "asked": minutes,
        "steps": [
            {"kind": s.kind, "title": s.title, "minutes": s.minutes, "href": s.href} for s in steps
        ],
    }
