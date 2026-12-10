"""The learner's own corrections to the links around a concept. Never changes the shared graph."""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.intelligence.graph_learning.core.learner_graph import (
    ACTIONS,
    Choice,
    Link,
    clean_label,
    merge,
)
from app.intelligence.graph_learning.data.models import LearnerLinkChoice
from app.intelligence.graph_learning.data.repository import GraphLearningRepository
from app.intelligence.graph_learning.service.errors import GraphInvalidError, GraphNotFoundError
from app.models.knowledge import RELATIONSHIP_TYPES, SYMMETRIC_TYPES


async def view(db: AsyncSession, user_id: uuid.UUID, concept_id: uuid.UUID) -> dict[str, Any]:
    repo = GraphLearningRepository(db)
    name = await repo.node_name(user_id, concept_id)
    if name is None:
        raise GraphNotFoundError()
    extracted = [Link(str(s), str(t), r) for s, t, r in await repo.edges(user_id, concept_id)]
    rows = await repo.choices(user_id, concept_id)
    choices = [
        Choice(
            str(c.id),
            Link(str(c.source_node_id), str(c.target_node_id), c.relationship_type),
            c.action,
            c.label,
        )
        for c in rows
    ]
    merged = merge(extracted, choices)
    ids = {uuid.UUID(x) for m in merged for x in (m.link.source, m.link.target)}
    names = await repo.names(user_id, list(ids))
    me = str(concept_id)
    items = []
    for m in merged:
        outgoing = m.link.source == me
        other = m.link.target if outgoing else m.link.source
        items.append(
            {
                "choice_id": uuid.UUID(m.choice_id) if m.choice_id else None,
                "other_id": uuid.UUID(other),
                "other_name": names.get(uuid.UUID(other), ""),
                "relationship_type": m.link.relation,
                "outgoing": outgoing,
                "status": m.status,
                "origin": m.origin,
                "label": m.label,
            }
        )
    return {"concept_id": concept_id, "name": name, "links": items}


async def choose(
    db: AsyncSession,
    user_id: uuid.UUID,
    concept_id: uuid.UUID,
    other_id: uuid.UUID,
    relation: str,
    outgoing: bool,
    action: str,
    label: str | None,
) -> dict[str, Any]:
    if action not in ACTIONS or relation not in RELATIONSHIP_TYPES or other_id == concept_id:
        raise GraphInvalidError()
    repo = GraphLearningRepository(db)
    names = await repo.names(user_id, [concept_id, other_id])
    if len(names) != 2:
        raise GraphNotFoundError()  # either concept is not the learner's
    source, target = (concept_id, other_id) if outgoing else (other_id, concept_id)
    if relation in SYMMETRIC_TYPES and str(source) > str(target):
        source, target = target, source  # stored once, as the extracted graph does
    known = set(await repo.edges(user_id, concept_id))
    exists = (source, target, relation) in known
    if action == "add" and exists:
        raise GraphInvalidError()  # it is already on the map
    if action in ("accept", "reject") and not exists:
        raise GraphNotFoundError()
    row = await repo.find(user_id, source, target, relation)
    if row is None:
        row = LearnerLinkChoice(
            user_id=user_id,
            source_node_id=source,
            target_node_id=target,
            relationship_type=relation,
            action=action,
            label=clean_label(label),
        )
        repo.add(row)
    else:
        row.action = action
        row.label = clean_label(label)
    await db.commit()
    return await view(db, user_id, concept_id)


async def undo(
    db: AsyncSession, user_id: uuid.UUID, concept_id: uuid.UUID, choice_id: uuid.UUID
) -> dict[str, Any]:
    repo = GraphLearningRepository(db)
    if await repo.node_name(user_id, concept_id) is None:
        raise GraphNotFoundError()
    if not await repo.delete(user_id, choice_id):
        raise GraphNotFoundError()
    await db.commit()
    return await view(db, user_id, concept_id)
