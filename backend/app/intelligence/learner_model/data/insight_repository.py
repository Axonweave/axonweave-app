"""Dismissed insight cards. Owner-scoped."""

from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.intelligence.learner_model.data.models import InsightDismissal


class InsightRepository:
    def __init__(self, db: AsyncSession) -> None:
        self._db = db

    async def dismissed(self, user_id: uuid.UUID) -> set[str]:
        rows = await self._db.execute(
            select(InsightDismissal.card_key).where(InsightDismissal.user_id == user_id)
        )
        return {r[0] for r in rows.all()}

    async def dismiss(self, user_id: uuid.UUID, key: str) -> None:
        await self._db.execute(
            insert(InsightDismissal)
            .values(user_id=user_id, card_key=key)
            .on_conflict_do_nothing(constraint="uq_insight_dismissals_key")
        )
