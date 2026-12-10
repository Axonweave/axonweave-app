"""Related concepts in the learner's other subjects, from document embeddings and verified quotes.

Only the learner's own subjects and documents are searched (owner filter on every query). The
result is a suggestion; nothing is linked or saved."""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import and_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.intelligence.graph_learning.core.cross_subject import Candidate, rank
from app.intelligence.graph_learning.service.errors import GraphNotFoundError
from app.models.document_chunk import DocumentChunk
from app.models.knowledge import KnowledgeEvidence, KnowledgeNode
from app.models.subject import Subject
from app.models.workspace import Workspace

SOURCE_CHUNKS = 3
NEIGHBOURS = 15


def _evidence_join(chunk_cls: Any = DocumentChunk) -> Any:
    return and_(
        KnowledgeEvidence.document_version_id == chunk_cls.document_version_id,
        KnowledgeEvidence.chunk_index == chunk_cls.chunk_index,
        KnowledgeEvidence.user_id == chunk_cls.user_id,
    )


async def suggest(db: AsyncSession, user_id: uuid.UUID, concept_id: uuid.UUID) -> dict[str, Any]:
    node = (
        await db.execute(
            select(KnowledgeNode.id, KnowledgeNode.name, KnowledgeNode.subject_id).where(
                KnowledgeNode.id == concept_id, KnowledgeNode.user_id == user_id
            )
        )
    ).first()
    if node is None:
        raise GraphNotFoundError()
    own_subject = node.subject_id
    sources = (
        await db.execute(
            select(DocumentChunk.embedding, DocumentChunk.embedding_model)
            .join(KnowledgeEvidence, _evidence_join())
            .where(
                KnowledgeEvidence.user_id == user_id,
                KnowledgeEvidence.knowledge_node_id == concept_id,
                KnowledgeEvidence.source_kind == "document",
                KnowledgeEvidence.stale.is_(False),
                DocumentChunk.embedding.is_not(None),
            )
            .limit(SOURCE_CHUNKS)
        )
    ).all()
    cands: list[Candidate] = []
    other_subject = [KnowledgeNode.subject_id != own_subject] if own_subject else []
    for vector, model in sources:
        distance = DocumentChunk.embedding.cosine_distance(vector)
        rows = (
            await db.execute(
                select(
                    KnowledgeNode.id,
                    KnowledgeNode.subject_id,
                    KnowledgeEvidence.quote,
                    distance.label("distance"),
                )
                .select_from(DocumentChunk)
                .join(KnowledgeEvidence, _evidence_join())
                .join(KnowledgeNode, KnowledgeNode.id == KnowledgeEvidence.knowledge_node_id)
                .where(
                    DocumentChunk.user_id == user_id,
                    DocumentChunk.embedding.is_not(None),
                    DocumentChunk.embedding_model == model,
                    KnowledgeEvidence.user_id == user_id,
                    KnowledgeEvidence.source_kind == "document",
                    KnowledgeEvidence.stale.is_(False),
                    KnowledgeNode.user_id == user_id,
                    KnowledgeNode.archived_at.is_(None),
                    KnowledgeNode.subject_id.is_not(None),
                    *other_subject,
                )
                .order_by(distance)
                .limit(NEIGHBOURS)
            )
        ).all()
        cands += [Candidate(str(i), str(s), max(0.0, 1.0 - float(d)), q) for i, s, q, d in rows]
    ranked = rank(cands, str(own_subject) if own_subject else "")
    if not ranked:
        return {"concept_id": concept_id, "suggestions": []}
    ids = [uuid.UUID(c.concept_id) for c in ranked]
    name_rows = await db.execute(
        select(KnowledgeNode.id, KnowledgeNode.name).where(
            KnowledgeNode.user_id == user_id, KnowledgeNode.id.in_(ids)
        )
    )
    names: dict[uuid.UUID, str] = {i: n for i, n in name_rows.all()}  # noqa: C416
    subject_rows = await db.execute(
        select(Subject.id, Subject.name)
        .join(Workspace, Workspace.id == Subject.workspace_id)
        .where(
            Workspace.user_id == user_id,
            Subject.id.in_([uuid.UUID(c.subject_id) for c in ranked]),
        )
    )
    subs: dict[uuid.UUID, str] = {i: n for i, n in subject_rows.all()}  # noqa: C416
    return {
        "concept_id": concept_id,
        "suggestions": [
            {
                "concept_id": uuid.UUID(c.concept_id),
                "name": names.get(uuid.UUID(c.concept_id), ""),
                "subject_id": uuid.UUID(c.subject_id),
                "subject_name": subs.get(uuid.UUID(c.subject_id), ""),
                "similarity": round(c.similarity, 3),
                "quote": c.quote,
            }
            for c in ranked
        ],
    }
