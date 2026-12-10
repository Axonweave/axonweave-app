"""Reads what the interference rule needs. Every query is scoped to the owner."""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.document_chunk import DocumentChunk
from app.models.knowledge import KnowledgeEdge, KnowledgeEvidence, KnowledgeNode
from app.models.learner import LearnerEvidence


class InterferenceRepository:
    def __init__(self, db: AsyncSession) -> None:
        self._db = db

    async def nodes(
        self, user_id: uuid.UUID, subject_id: uuid.UUID, limit: int
    ) -> dict[uuid.UUID, str]:
        rows = await self._db.execute(
            select(KnowledgeNode.id, KnowledgeNode.name)
            .where(KnowledgeNode.user_id == user_id, KnowledgeNode.subject_id == subject_id)
            .order_by(KnowledgeNode.id)
            .limit(limit)
        )
        return {r[0]: r[1] for r in rows.all()}

    async def chunk_embeddings(
        self, user_id: uuid.UUID, node_ids: list[uuid.UUID]
    ) -> dict[uuid.UUID, list[list[float]]]:
        """Embeddings of the chunks each concept was extracted from (its evidence)."""
        rows = await self._db.execute(
            select(KnowledgeEvidence.knowledge_node_id, DocumentChunk.embedding)
            .join(DocumentChunk, DocumentChunk.id == KnowledgeEvidence.chunk_id)
            .where(
                KnowledgeEvidence.user_id == user_id,
                KnowledgeEvidence.knowledge_node_id.in_(node_ids),
                DocumentChunk.user_id == user_id,
                DocumentChunk.embedding.is_not(None),
            )
        )
        out: dict[uuid.UUID, list[list[float]]] = {}
        for node_id, emb in rows.all():
            out.setdefault(node_id, []).append([float(x) for x in emb])
        return out

    async def errors(
        self, user_id: uuid.UUID, node_ids: list[uuid.UUID], wrong_below: float
    ) -> list[tuple[uuid.UUID, datetime]]:
        rows = await self._db.execute(
            select(LearnerEvidence.knowledge_node_id, LearnerEvidence.occurred_at).where(
                LearnerEvidence.user_id == user_id,
                LearnerEvidence.knowledge_node_id.in_(node_ids),
                LearnerEvidence.evidence_value < wrong_below,
            )
        )
        return [(r[0], r[1]) for r in rows.all()]

    async def contrasts(
        self, user_id: uuid.UUID, node_ids: list[uuid.UUID]
    ) -> list[tuple[uuid.UUID, uuid.UUID]]:
        rows = await self._db.execute(
            select(KnowledgeEdge.source_node_id, KnowledgeEdge.target_node_id).where(
                KnowledgeEdge.user_id == user_id,
                KnowledgeEdge.relationship_type == "CONTRASTS_WITH",
                KnowledgeEdge.source_node_id.in_(node_ids),
                KnowledgeEdge.target_node_id.in_(node_ids),
            )
        )
        return [(r[0], r[1]) for r in rows.all()]
