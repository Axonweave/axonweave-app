"""Daily aggregates sent by a learner's device, and the local-first switch. Owner-scoped."""

from __future__ import annotations

import uuid
from collections.abc import Sequence
from datetime import date

from sqlalchemy import delete, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.intelligence.trust.core.local_profile import Day
from app.intelligence.trust.data.models import LocalProfileDay
from app.models.user_preferences import UserPreferences


class LocalProfileRepository:
    def __init__(self, db: AsyncSession) -> None:
        self._db = db

    async def enabled(self, user_id: uuid.UUID) -> bool:
        return bool(
            (
                await self._db.execute(
                    select(UserPreferences.local_profile).where(UserPreferences.user_id == user_id)
                )
            ).scalar_one_or_none()
        )

    async def set_enabled(self, user_id: uuid.UUID, on: bool) -> None:
        await self._db.execute(
            update(UserPreferences)
            .where(UserPreferences.user_id == user_id)
            .values(local_profile=on)
        )

    async def days(self, user_id: uuid.UUID, limit: int) -> list[tuple[date, int]]:
        rows = await self._db.execute(
            select(LocalProfileDay.day, LocalProfileDay.events)
            .where(LocalProfileDay.user_id == user_id)
            .order_by(LocalProfileDay.day.desc())
            .limit(limit)
        )
        return [(d, n) for d, n in rows.all()]  # noqa: C416

    async def upsert(self, user_id: uuid.UUID, days: Sequence[Day]) -> None:
        for d in days:
            stmt = insert(LocalProfileDay).values(
                id=uuid.uuid4(), user_id=user_id, day=d.day, events=d.events
            )
            await self._db.execute(
                stmt.on_conflict_do_update(
                    constraint="uq_local_profile_days_day",
                    set_={"events": d.events},
                )
            )

    async def delete_all(self, user_id: uuid.UUID) -> int:
        result = await self._db.execute(
            delete(LocalProfileDay).where(LocalProfileDay.user_id == user_id)
        )
        return int(result.rowcount or 0)
