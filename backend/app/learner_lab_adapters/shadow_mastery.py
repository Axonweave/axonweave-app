"""B2: prerequisite-aware mastery (the lab's rb-2) computed next to the app's own estimate.

Shadow mode: this only reads. The learner never sees these numbers, and nothing the app shows or
schedules changes. It exists so the two can be compared on real data before anything switches.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.learner_lab.contracts import Params
from app.learner_lab.mastery_rb2 import rb2
from app.learner_lab_adapters.errors import LearnerLabDisabledError
from app.learner_lab_adapters.graph import load_subject_graph

MAX_ROWS = 500


async def shadow_mastery(
    db: AsyncSession, user_id: uuid.UUID, subject_id: uuid.UUID
) -> dict[str, Any]:
    if not get_settings().learner_lab_enabled:
        raise LearnerLabDisabledError
    params = Params()
    graph = await load_subject_graph(db, user_id, subject_id, params)
    now = datetime.now(UTC)
    shadow, explain = rb2(graph.current, graph.edges, now, params)
    rows: list[dict[str, Any]] = []
    for cid in sorted(graph.names, key=lambda c: graph.names[c].lower())[:MAX_ROWS]:
        current = graph.current[cid]
        new = shadow[cid]
        why = explain[cid]
        rows.append(
            {
                "concept_id": cid,
                "name": graph.names[cid],
                "current_mastery": round(current.mastery, 3),
                "shadow_mastery": round(new.mastery, 3),
                "difference": round(new.mastery - current.mastery, 3),
                "evidence_count": graph.evidence_count.get(cid, 0),
                "prerequisite_lift": round(why["prereq_lift"], 3),
                "forgetting_drop": round(why["forgetting_drop"], 3),
            }
        )
    moved = [r for r in rows if abs(float(r["difference"])) >= 0.1]
    return {
        "mode": "shadow",
        "concepts": len(graph.names),
        "moved_by_ten_points": len(moved),
        "rows": rows,
    }
