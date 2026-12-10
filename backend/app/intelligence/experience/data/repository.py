"""Milestones and the learner's concept mastery. Owner-scoped."""

from __future__ import annotations

import uuid
from collections import defaultdict
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.intelligence.experience.data.models import ConceptMilestone
from app.models.knowledge import KnowledgeNode
from app.models.learner import LearnerConceptState


class ExperienceRepository:
    def __init__(self, db: AsyncSession) -> None:
        self._db = db

    async def mastery(self, user_id: uuid.UUID) -> dict[str, float]:
        rows = await self._db.execute(
            select(LearnerConceptState.knowledge_node_id, LearnerConceptState.mastery_estimate)
            .join(KnowledgeNode, KnowledgeNode.id == LearnerConceptState.knowledge_node_id)
            .where(
                LearnerConceptState.user_id == user_id,
                LearnerConceptState.mastery_estimate.is_not(None),
                KnowledgeNode.user_id == user_id,
                KnowledgeNode.archived_at.is_(None),
            )
        )
        return {str(c): float(m) for c, m in rows.all()}

    async def milestones(self, user_id: uuid.UUID) -> tuple[dict[str, set[str]], datetime | None]:
        """(concept id -> kinds reached, latest time a message was shown)."""
        rows = await self._db.execute(
            select(
                ConceptMilestone.concept_id, ConceptMilestone.kind, ConceptMilestone.shown_at
            ).where(ConceptMilestone.user_id == user_id)
        )
        known: dict[str, set[str]] = defaultdict(set)
        shown: datetime | None = None
        for cid, kind, at in rows.all():
            known[str(cid)].add(kind)
            if at is not None and (shown is None or at > shown):
                shown = at
        return dict(known), shown

    async def any_rows(self, user_id: uuid.UUID) -> bool:
        return (
            await self._db.execute(
                select(ConceptMilestone.id).where(ConceptMilestone.user_id == user_id).limit(1)
            )
        ).first() is not None

    def add(
        self, user_id: uuid.UUID, concept_id: str, kind: str, now: datetime, shown: bool
    ) -> None:
        self._db.add(
            ConceptMilestone(
                user_id=user_id,
                concept_id=uuid.UUID(concept_id),
                kind=kind,
                reached_at=now,
                shown_at=now if shown else None,
            )
        )

    async def name(self, user_id: uuid.UUID, concept_id: str) -> str | None:
        return (
            await self._db.execute(
                select(KnowledgeNode.name).where(
                    KnowledgeNode.id == uuid.UUID(concept_id), KnowledgeNode.user_id == user_id
                )
            )
        ).scalar_one_or_none()
