"""Named groups of concepts the learner mixes up.

The groups come from code (see `core/misconceptions.py`). The model is asked only to write a short
label and one example from the concept NAMES; it never sees anything the learner typed, and its
answer is length-checked before it is stored."""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.orchestration.runtime import AiRuntime
from app.intelligence.learner_model.core.interference import Params as PairParams
from app.intelligence.learner_model.core.misconceptions import Cluster, cluster_pairs
from app.intelligence.learner_model.data.misconception_repository import MisconceptionRepository
from app.intelligence.learner_model.service.interference import pairs_for
from app.intelligence.shared.llm import write_json

LABEL_MAX = 60  # characters of a cluster label
EXAMPLE_MAX = 200  # characters of the example
PAIR_LIMIT = 40  # pairs considered before clustering

SYSTEM_PROMPT = (
    "You help a student see which ideas they tend to confuse. You are given the names of "
    "concepts the student mixes up. Reply with JSON only: "
    '{"label": a short plain phrase naming the mix-up (under 60 characters), '
    '"example": one short sentence showing how the concepts differ (under 200 characters)}. '
    "Use only the concept names given. Do not address the student by name or add advice."
)
SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {"label": {"type": "string"}, "example": {"type": "string"}},
    "required": ["label", "example"],
    "additionalProperties": False,
}


def _clean(value: object, limit: int) -> str | None:
    if not isinstance(value, str):
        return None
    text = " ".join(value.split())
    return text if 0 < len(text) <= limit else None


async def _clusters(
    db: AsyncSession, user_id: uuid.UUID, subject_id: uuid.UUID
) -> tuple[list[Cluster], dict[str, str]]:
    pairs, names = await pairs_for(db, user_id, subject_id, PairParams(max_pairs=PAIR_LIMIT))
    return cluster_pairs(pairs), names


async def view(db: AsyncSession, user_id: uuid.UUID, subject_id: uuid.UUID) -> list[dict[str, Any]]:
    clusters, names = await _clusters(db, user_id, subject_id)
    saved = await MisconceptionRepository(db).labels(user_id, subject_id, [c.key for c in clusters])
    return [
        {
            "key": c.key,
            "concepts": [{"id": i, "name": names[i]} for i in c.concept_ids],
            "label": saved[c.key][0] if c.key in saved else None,
            "example": saved[c.key][1] if c.key in saved else None,
        }
        for c in clusters
    ]


async def refresh(
    db: AsyncSession, runtime: AiRuntime, user_id: uuid.UUID, subject_id: uuid.UUID
) -> list[dict[str, Any]]:
    """Write labels for clusters that have none yet, then return the current view. When no model
    answers the clusters simply stay unnamed."""
    clusters, names = await _clusters(db, user_id, subject_id)
    repo = MisconceptionRepository(db)
    saved = await repo.labels(user_id, subject_id, [c.key for c in clusters])
    for c in clusters:
        if c.key in saved:
            continue
        turn = "Concepts: " + "; ".join(names[i] for i in c.concept_ids)
        reply = await write_json(
            db,
            runtime,
            user_id,
            system_prompt=SYSTEM_PROMPT,
            user_turn=turn,
            schema=SCHEMA,
            tag="misconception_label",
        )
        label = _clean((reply or {}).get("label"), LABEL_MAX)
        example = _clean((reply or {}).get("example"), EXAMPLE_MAX)
        if label and example:
            await repo.save(user_id, subject_id, c.key, list(c.concept_ids), label, example)
            await db.commit()
    return await view(db, user_id, subject_id)
