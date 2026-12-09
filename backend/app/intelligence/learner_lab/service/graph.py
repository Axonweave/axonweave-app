"""Loads one subject's concept graph and the learner's current state as the lab's plain types.

Everything is scoped by the owner, and a subject that is not the caller's is a 404. Only nodes of
this subject (and edges between them) are returned; archived nodes are skipped."""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.intelligence.learner_lab.core.contracts import ConceptState, Edge, Params
from app.intelligence.learner_lab.data.repository import LearnerEventRepository
from app.intelligence.learner_lab.service.errors import LearnerEventTargetNotFoundError
from app.models.knowledge import KnowledgeEdge, KnowledgeNode
from app.models.learner import LearnerConceptState

DEFAULT_EDGE_CONFIDENCE = 0.5  # an edge with no stored confidence counts as "unsure"


@dataclass(frozen=True)
class SubjectGraph:
    names: dict[str, str]  # concept id -> name
    edges: list[Edge]
    current: dict[str, ConceptState]  # the app's own mastery estimate, as the lab's type
    evidence_count: dict[str, int]


def _f(value: Decimal | None, default: float) -> float:
    return default if value is None else float(value)


async def load_subject_graph(
    db: AsyncSession, user_id: uuid.UUID, subject_id: uuid.UUID, params: Params
) -> SubjectGraph:
    if not await LearnerEventRepository(db).owns_subject(user_id, subject_id):
        raise LearnerEventTargetNotFoundError
    nodes = (
        await db.execute(
            select(KnowledgeNode.id, KnowledgeNode.name).where(
                KnowledgeNode.user_id == user_id,
                KnowledgeNode.subject_id == subject_id,
                KnowledgeNode.archived_at.is_(None),
            )
        )
    ).all()
    names = {str(n.id): n.name for n in nodes}
    ids = [n.id for n in nodes]
    if not ids:
        return SubjectGraph({}, [], {}, {})
    edge_rows = (
        await db.execute(
            select(
                KnowledgeEdge.source_node_id,
                KnowledgeEdge.target_node_id,
                KnowledgeEdge.relationship_type,
                KnowledgeEdge.confidence,
            ).where(
                KnowledgeEdge.user_id == user_id,
                KnowledgeEdge.source_node_id.in_(ids),
                KnowledgeEdge.target_node_id.in_(ids),
            )
        )
    ).all()
    edges = [
        Edge(
            str(e.source_node_id),
            str(e.target_node_id),
            e.relationship_type,
            _f(e.confidence, DEFAULT_EDGE_CONFIDENCE),
        )
        for e in edge_rows
    ]
    state_rows = (
        await db.execute(
            select(LearnerConceptState).where(
                LearnerConceptState.user_id == user_id,
                LearnerConceptState.knowledge_node_id.in_(ids),
            )
        )
    ).scalars()
    current: dict[str, ConceptState] = {}
    counts: dict[str, int] = {}
    for s in state_rows:
        cid = str(s.knowledge_node_id)
        last: datetime | None = s.last_evidence_at
        current[cid] = ConceptState(
            cid,
            _f(s.mastery_estimate, params.prior_mastery),
            _f(s.confidence, 0.0),
            last,
            params.default_stability_days,
        )
        counts[cid] = s.evidence_count
    for cid in names:  # concepts with no state row yet are unseen
        current.setdefault(
            cid, ConceptState(cid, params.prior_mastery, 0.0, None, params.default_stability_days)
        )
    return SubjectGraph(names, edges, current, counts)
