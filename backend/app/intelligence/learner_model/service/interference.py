"""Confusable concept pairs for one subject."""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.intelligence.learner_lab.data.repository import LearnerEventRepository
from app.intelligence.learner_lab.service.errors import LearnerEventTargetNotFoundError
from app.intelligence.learner_model.core.interference import (
    ConceptVector,
    ConfusablePair,
    ErrorMark,
    Params,
    find_confusable,
)
from app.intelligence.learner_model.data.interference_repository import InterferenceRepository

MAX_CONCEPTS = 150  # concepts of a subject considered
WRONG_BELOW = 0.5  # evidence value under this counts as an error


def _mean(vectors: list[list[float]]) -> tuple[float, ...]:
    n = len(vectors)
    return tuple(sum(v[i] for v in vectors) / n for i in range(len(vectors[0])))


async def pairs_for(
    db: AsyncSession, user_id: uuid.UUID, subject_id: uuid.UUID, params: Params | None = None
) -> tuple[list[ConfusablePair], dict[str, str]]:
    """Confusable pairs of a subject and the concept names (id -> name). 404 if not the owner's."""
    if not await LearnerEventRepository(db).owns_subject(user_id, subject_id):
        raise LearnerEventTargetNotFoundError
    repo = InterferenceRepository(db)
    names = await repo.nodes(user_id, subject_id, MAX_CONCEPTS)
    if not names:
        return [], {}
    ids = list(names)
    embeddings = await repo.chunk_embeddings(user_id, ids)
    vectors = [ConceptVector(str(c), _mean(v)) for c, v in embeddings.items() if v]
    errors = [ErrorMark(str(c), t) for c, t in await repo.errors(user_id, ids, WRONG_BELOW)]
    contrasts = [(str(a), str(b)) for a, b in await repo.contrasts(user_id, ids)]
    return find_confusable(vectors, errors, contrasts, params), {
        str(i): n for i, n in names.items()
    }


async def view(db: AsyncSession, user_id: uuid.UUID, subject_id: uuid.UUID) -> list[dict[str, Any]]:
    pairs, by_id = await pairs_for(db, user_id, subject_id)
    return [
        {
            "a_id": p.a,
            "a_name": by_id[p.a],
            "b_id": p.b,
            "b_name": by_id[p.b],
            "similarity": round(p.similarity, 3),
            "together": p.cooccur,
        }
        for p in pairs
    ]
