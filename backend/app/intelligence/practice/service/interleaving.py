"""Re-orders a list of concepts: simple ones interleaved across chapters, complex ones kept."""

from __future__ import annotations

import uuid
from collections import defaultdict
from collections.abc import Sequence
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.intelligence.learner_lab.core.contracts import Params as LabParams
from app.intelligence.learner_lab.core.mastery_rb2 import BACKWARD_RELATIONS, FORWARD_RELATIONS
from app.intelligence.learner_lab.service.graph import load_subject_graph
from app.intelligence.practice.core.interleaving import Item, Params, complexity, interleave
from app.models.knowledge import KnowledgeNode


async def chapters(db: AsyncSession, user_id: uuid.UUID, ids: Sequence[str]) -> dict[str, str]:
    """Concept id -> chapter id (or "none"), for the learner's own concepts only."""
    rows = await db.execute(
        select(KnowledgeNode.id, KnowledgeNode.chapter_id).where(
            KnowledgeNode.user_id == user_id, KnowledgeNode.id.in_([uuid.UUID(i) for i in ids])
        )
    )
    return {str(i): str(c) if c else "none" for i, c in rows.all()}


def prereq_map(
    edges: Sequence[Any], forward: frozenset[str], backward: frozenset[str]
) -> dict[str, list[str]]:
    """Concept -> its direct prerequisites, from the graph edges."""
    out: dict[str, set[str]] = defaultdict(set)
    for e in edges:
        if e.relation in forward:
            pre, dep = e.from_id, e.to_id
        elif e.relation in backward:
            pre, dep = e.to_id, e.from_id
        else:
            continue
        if pre != dep:
            out[dep].add(pre)
    return {k: sorted(v) for k, v in out.items()}


async def reorder(
    db: AsyncSession,
    user_id: uuid.UUID,
    concept_ids: Sequence[str],
    prereqs: dict[str, list[str]],
) -> list[str]:
    if len(concept_ids) < 3:
        return list(concept_ids)
    group = await chapters(db, user_id, concept_ids)
    items = [Item(c, group.get(c, "none")) for c in concept_ids]
    return interleave(items, prereqs)


async def mix_view(
    db: AsyncSession, user_id: uuid.UUID, subject_id: uuid.UUID
) -> list[dict[str, Any]]:
    """How each of a subject's concepts would be practised: interleaved (simple) or blocked."""
    graph = await load_subject_graph(db, user_id, subject_id, LabParams())
    prereqs = prereq_map(graph.edges, FORWARD_RELATIONS, BACKWARD_RELATIONS)
    p = Params()
    out = []
    for cid in sorted(graph.names, key=lambda c: graph.names[c]):
        count, depth = complexity(cid, prereqs)
        hard = count >= p.complex_prereqs or depth >= p.complex_depth
        out.append(
            {
                "concept_id": cid,
                "name": graph.names[cid],
                "prerequisites": count,
                "depth": depth,
                "mode": "block" if hard else "interleave",
            }
        )
    return out
