"""Busy blocks and the study window. Owner-scoped."""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.intelligence.learner_model.data.models import LearnerGoal
from app.intelligence.planning.data.models import CalendarBlock


class PlanningRepository:
    def __init__(self, db: AsyncSession) -> None:
        self._db = db

    async def replace_blocks(
        self, user_id: uuid.UUID, blocks: list[tuple[datetime, datetime]]
    ) -> None:
        await self._db.execute(delete(CalendarBlock).where(CalendarBlock.user_id == user_id))
        self._db.add_all(CalendarBlock(user_id=user_id, starts_at=s, ends_at=e) for s, e in blocks)

    async def clear_blocks(self, user_id: uuid.UUID) -> int:
        result = await self._db.execute(
            delete(CalendarBlock).where(CalendarBlock.user_id == user_id)
        )
        return int(result.rowcount or 0)

    async def blocks(self, user_id: uuid.UUID, since: datetime) -> list[tuple[datetime, datetime]]:
        rows = await self._db.execute(
            select(CalendarBlock.starts_at, CalendarBlock.ends_at)
            .where(CalendarBlock.user_id == user_id, CalendarBlock.ends_at > since)
            .order_by(CalendarBlock.starts_at)
        )
        return list(rows.tuples().all())

    async def window(self, user_id: uuid.UUID) -> tuple[int, int] | None:
        row = (
            await self._db.execute(
                select(LearnerGoal.preferred_start_hour, LearnerGoal.preferred_end_hour).where(
                    LearnerGoal.user_id == user_id
                )
            )
        ).first()
        return (row[0], row[1]) if row and row[0] is not None and row[1] is not None else None
