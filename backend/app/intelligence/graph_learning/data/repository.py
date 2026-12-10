"""The learner's link choices and the extracted links they apply to. Owner-scoped."""

from __future__ import annotations

import uuid

from sqlalchemy import delete, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.intelligence.graph_learning.data.models import LearnerLinkChoice
from app.models.knowledge import KnowledgeEdge, KnowledgeNode


class GraphLearningRepository:
    def __init__(self, db: AsyncSession) -> None:
        self._db = db

    async def node_name(self, user_id: uuid.UUID, node_id: uuid.UUID) -> str | None:
        return (
            await self._db.execute(
                select(KnowledgeNode.name).where(
                    KnowledgeNode.id == node_id, KnowledgeNode.user_id == user_id
                )
            )
        ).scalar_one_or_none()

    async def names(self, user_id: uuid.UUID, ids: list[uuid.UUID]) -> dict[uuid.UUID, str]:
        rows = await self._db.execute(
            select(KnowledgeNode.id, KnowledgeNode.name).where(
                KnowledgeNode.user_id == user_id, KnowledgeNode.id.in_(ids)
            )
        )
        return {i: n for i, n in rows.all()}  # noqa: C416

    async def edges(
        self, user_id: uuid.UUID, node_id: uuid.UUID
    ) -> list[tuple[uuid.UUID, uuid.UUID, str]]:
        rows = await self._db.execute(
            select(
                KnowledgeEdge.source_node_id,
                KnowledgeEdge.target_node_id,
                KnowledgeEdge.relationship_type,
            ).where(
                KnowledgeEdge.user_id == user_id,
                or_(
                    KnowledgeEdge.source_node_id == node_id, KnowledgeEdge.target_node_id == node_id
                ),
            )
        )
        return [(s, t, r) for s, t, r in rows.all()]  # noqa: C416

    async def choices(self, user_id: uuid.UUID, node_id: uuid.UUID) -> list[LearnerLinkChoice]:
        rows = await self._db.execute(
            select(LearnerLinkChoice)
            .where(
                LearnerLinkChoice.user_id == user_id,
                or_(
                    LearnerLinkChoice.source_node_id == node_id,
                    LearnerLinkChoice.target_node_id == node_id,
                ),
            )
            .order_by(LearnerLinkChoice.created_at, LearnerLinkChoice.id)
        )
        return list(rows.scalars().all())

    async def find(
        self, user_id: uuid.UUID, source: uuid.UUID, target: uuid.UUID, relation: str
    ) -> LearnerLinkChoice | None:
        return (
            await self._db.execute(
                select(LearnerLinkChoice).where(
                    LearnerLinkChoice.user_id == user_id,
                    LearnerLinkChoice.source_node_id == source,
                    LearnerLinkChoice.target_node_id == target,
                    LearnerLinkChoice.relationship_type == relation,
                )
            )
        ).scalar_one_or_none()

    def add(self, row: LearnerLinkChoice) -> None:
        self._db.add(row)

    async def delete(self, user_id: uuid.UUID, choice_id: uuid.UUID) -> bool:
        result = await self._db.execute(
            delete(LearnerLinkChoice).where(
                LearnerLinkChoice.id == choice_id, LearnerLinkChoice.user_id == user_id
            )
        )
        return bool(result.rowcount)
