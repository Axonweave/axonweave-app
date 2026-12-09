"""Database access for onboarding answers, always scoped to the owner."""

from __future__ import annotations

import uuid
from datetime import date, datetime

from sqlalchemy import delete, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.intelligence.learner_model.data.models import LearnerGoal, SubjectExam
from app.models.subject import Subject
from app.models.workspace import Workspace


class OnboardingRepository:
    def __init__(self, db: AsyncSession) -> None:
        self._db = db

    async def goal(self, user_id: uuid.UUID) -> LearnerGoal | None:
        return (
            await self._db.execute(select(LearnerGoal).where(LearnerGoal.user_id == user_id))
        ).scalar_one_or_none()

    async def save_goal(
        self,
        user_id: uuid.UUID,
        goal: str | None,
        start: int | None,
        end: int | None,
        skipped_at: datetime | None,
    ) -> None:
        values = {
            "goal": goal,
            "preferred_start_hour": start,
            "preferred_end_hour": end,
            "skipped_at": skipped_at,
        }
        stmt = insert(LearnerGoal).values(user_id=user_id, **values)
        await self._db.execute(stmt.on_conflict_do_update(index_elements=["user_id"], set_=values))

    async def exams(self, user_id: uuid.UUID) -> list[tuple[uuid.UUID, str, date]]:
        """(subject id, subject name, exam date) for this learner's subjects, soonest first."""
        rows = (
            await self._db.execute(
                select(SubjectExam.subject_id, Subject.name, SubjectExam.exam_date)
                .join(Subject, Subject.id == SubjectExam.subject_id)
                .join(Workspace, Workspace.id == Subject.workspace_id)
                .where(SubjectExam.user_id == user_id, Workspace.user_id == user_id)
                .order_by(SubjectExam.exam_date, Subject.name)
            )
        ).all()
        return [(r[0], r[1], r[2]) for r in rows]

    async def set_exam(self, user_id: uuid.UUID, subject_id: uuid.UUID, exam: date) -> None:
        stmt = insert(SubjectExam).values(user_id=user_id, subject_id=subject_id, exam_date=exam)
        await self._db.execute(
            stmt.on_conflict_do_update(
                constraint="uq_subject_exams_user_subject", set_={"exam_date": exam}
            )
        )

    async def clear_exam(self, user_id: uuid.UUID, subject_id: uuid.UUID) -> None:
        await self._db.execute(
            delete(SubjectExam).where(
                SubjectExam.user_id == user_id, SubjectExam.subject_id == subject_id
            )
        )
