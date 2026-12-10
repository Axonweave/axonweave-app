"""Experiments and the recall counts they compare. Owner-scoped."""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.intelligence.learner_lab.data.models import LearnerEvent
from app.intelligence.trust.data.models import PersonalExperiment


class ExperimentRepository:
    def __init__(self, db: AsyncSession) -> None:
        self._db = db

    async def running(self, user_id: uuid.UUID) -> PersonalExperiment | None:
        return (
            await self._db.execute(
                select(PersonalExperiment).where(
                    PersonalExperiment.user_id == user_id, PersonalExperiment.status == "running"
                )
            )
        ).scalar_one_or_none()

    async def latest_done(self, user_id: uuid.UUID) -> PersonalExperiment | None:
        return (
            (
                await self._db.execute(
                    select(PersonalExperiment)
                    .where(
                        PersonalExperiment.user_id == user_id,
                        PersonalExperiment.status != "running",
                    )
                    .order_by(PersonalExperiment.started_at.desc())
                    .limit(1)
                )
            )
            .scalars()
            .first()
        )

    def add(self, row: PersonalExperiment) -> None:
        self._db.add(row)

    async def recall_counts(
        self, user_id: uuid.UUID, start: datetime, end: datetime
    ) -> tuple[int, int]:
        """(correct, total) recall answers in [start, end)."""
        row = (
            await self._db.execute(
                select(func.count(), func.count().filter(LearnerEvent.correct.is_(True))).where(
                    LearnerEvent.user_id == user_id,
                    LearnerEvent.kind.in_(("answer", "recall")),
                    LearnerEvent.correct.is_not(None),
                    LearnerEvent.created_at >= start,
                    LearnerEvent.created_at < end,
                )
            )
        ).one()
        return int(row[1]), int(row[0])
