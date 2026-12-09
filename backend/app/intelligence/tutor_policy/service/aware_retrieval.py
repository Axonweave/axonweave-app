"""Re-orders a scoped tutor's retrieved passages using the learner's own mastery."""

from __future__ import annotations

import uuid
from collections import defaultdict
from collections.abc import Sequence
from typing import TypeVar

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.intelligence.tutor_policy.core.aware_retrieval import rerank
from app.models.knowledge import KnowledgeEvidence
from app.models.learner import LearnerConceptState

T = TypeVar("T")


async def reorder_hits(
    db: AsyncSession, user_id: uuid.UUID, hits: Sequence[T], chunk_ids: Sequence[uuid.UUID]
) -> list[T]:
    """`hits` and `chunk_ids` line up. Only the learner's own concepts and mastery are read."""
    if len(hits) < 2:
        return list(hits)
    rows = await db.execute(
        select(KnowledgeEvidence.chunk_id, LearnerConceptState.mastery_estimate)
        .join(
            LearnerConceptState,
            (LearnerConceptState.knowledge_node_id == KnowledgeEvidence.knowledge_node_id)
            & (LearnerConceptState.user_id == KnowledgeEvidence.user_id),
        )
        .where(
            KnowledgeEvidence.user_id == user_id,
            KnowledgeEvidence.chunk_id.in_(chunk_ids),
            LearnerConceptState.mastery_estimate.is_not(None),
        )
    )
    mastery: dict[str, list[float]] = defaultdict(list)
    for chunk_id, m in rows.all():
        mastery[str(chunk_id)].append(float(m))
    keys = [str(c) for c in chunk_ids]
    order = rerank(keys, mastery)
    by_key = dict(zip(keys, hits, strict=True))
    return [by_key[k] for k in order]
