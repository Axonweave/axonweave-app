"""Stores and reads named misconception clusters. Owner-scoped."""

from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.intelligence.learner_model.data.models import MisconceptionCluster


class MisconceptionRepository:
    def __init__(self, db: AsyncSession) -> None:
        self._db = db

    async def labels(
        self, user_id: uuid.UUID, subject_id: uuid.UUID, keys: list[str]
    ) -> dict[str, tuple[str, str]]:
        """cluster key -> (label, example)."""
        rows = await self._db.execute(
            select(
                MisconceptionCluster.cluster_key,
                MisconceptionCluster.label,
                MisconceptionCluster.example,
            ).where(
                MisconceptionCluster.user_id == user_id,
                MisconceptionCluster.subject_id == subject_id,
                MisconceptionCluster.cluster_key.in_(keys),
            )
        )
        return {r[0]: (r[1], r[2]) for r in rows.all()}

    async def save(
        self,
        user_id: uuid.UUID,
        subject_id: uuid.UUID,
        key: str,
        concept_ids: list[str],
        label: str,
        example: str,
    ) -> None:
        values = {"concept_ids": concept_ids, "label": label, "example": example}
        stmt = insert(MisconceptionCluster).values(
            user_id=user_id, subject_id=subject_id, cluster_key=key, **values
        )
        await self._db.execute(
            stmt.on_conflict_do_update(constraint="uq_misconception_clusters_key", set_=values)
        )
