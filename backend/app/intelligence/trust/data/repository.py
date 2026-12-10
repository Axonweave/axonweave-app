"""Database access for the privacy dashboard, always scoped to the owner."""

from __future__ import annotations

import uuid
from collections.abc import Sequence

from sqlalchemy import delete, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.intelligence.learner_lab.data.models import LearnerEvent
from app.models.user_preferences import UserPreferences


class PrivacyRepository:
    def __init__(self, db: AsyncSession) -> None:
        self._db = db

    async def counts_by_kind(self, user_id: uuid.UUID) -> dict[str, int]:
        rows = (
            await self._db.execute(
                select(LearnerEvent.kind, func.count())
                .where(LearnerEvent.user_id == user_id)
                .group_by(LearnerEvent.kind)
            )
        ).all()
        return {str(k): int(n) for k, n in rows}

    async def set_signals_off(self, user_id: uuid.UUID, keys: Sequence[str]) -> None:
        await self._db.execute(
            update(UserPreferences)
            .where(UserPreferences.user_id == user_id)
            .values(signals_off=sorted(set(keys)))
        )

    async def delete_kinds(self, user_id: uuid.UUID, kinds: Sequence[str]) -> int:
        if not kinds:
            return 0
        result = await self._db.execute(
            delete(LearnerEvent).where(
                LearnerEvent.user_id == user_id, LearnerEvent.kind.in_(kinds)
            )
        )
        return int(result.rowcount or 0)
