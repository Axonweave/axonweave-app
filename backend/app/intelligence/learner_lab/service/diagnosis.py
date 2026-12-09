"""B3: root-cause suspects for a concept the learner is struggling with.

Walks the prerequisite links of one concept and ranks the earlier concepts most likely to be the
reason. These are possibilities to check, never findings, and nothing is stored or changed."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.intelligence.learner_lab.core.contracts import Params
from app.intelligence.learner_lab.core.diagnosis import diagnose
from app.intelligence.learner_lab.service.errors import (
    LearnerEventTargetNotFoundError,
)
from app.intelligence.learner_lab.service.graph import load_subject_graph

TOP_K = 3
NOTE = "These are possible starting points to check. They are not a verdict on why you are stuck."


async def diagnose_concept(
    db: AsyncSession, user_id: uuid.UUID, subject_id: uuid.UUID, concept_id: uuid.UUID
) -> dict[str, Any]:
    params = Params()
    graph = await load_subject_graph(db, user_id, subject_id, params)
    target = str(concept_id)
    if target not in graph.names:  # not in this learner's subject: same answer as missing
        raise LearnerEventTargetNotFoundError
    suspects = diagnose(target, graph.current, graph.edges, datetime.now(UTC), params, TOP_K)
    return {
        "concept_id": target,
        "name": graph.names[target],
        "note": NOTE,
        "suspects": [
            {
                "concept_id": s.concept_id,
                "name": graph.names[s.concept_id],
                "suspicion": round(s.suspicion, 3),
                "path": [graph.names[c] for c in s.path],
                "reason": s.reason,
            }
            for s in suspects
            if s.concept_id in graph.names
        ],
    }
