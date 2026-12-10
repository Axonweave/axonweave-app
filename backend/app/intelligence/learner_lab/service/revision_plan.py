"""B4: a revision plan that fits a time budget.

Picks the concepts worth revising in the minutes the learner has, preferring ones that matter
(many others depend on them), are likely forgotten, and also help their neighbours. It only reads:
nothing is scheduled and the flashcard schedule is untouched.

Adapter choices (the lab takes these as inputs): importance is how many concepts list this one as a
prerequisite, scaled between 0.3 and 1; predicted recall is the learner's mastery after forgetting;
only concepts the learner has actually practised are offered, since you cannot revise what you have
not learned yet."""

from __future__ import annotations

import uuid
from dataclasses import replace
from datetime import UTC, datetime
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.intelligence.flags import is_enabled
from app.intelligence.learner_lab.core.contracts import Params
from app.intelligence.learner_lab.core.mastery_rb2 import BACKWARD_RELATIONS, FORWARD_RELATIONS, rb2
from app.intelligence.learner_lab.core.revision_budget import RevisionConcept, select
from app.intelligence.learner_lab.service.graph import load_subject_graph
from app.intelligence.learner_model.service.concept_forgetting import (
    stabilities as concept_stabilities,
)
from app.intelligence.practice.service.interleaving import prereq_map, reorder
from app.intelligence.shared.explain import why_for

MIN_BUDGET = 5
MAX_BUDGET = 240
DEFAULT_BUDGET = 30


def _dependents(edges: list[Any], names: set[str]) -> dict[str, int]:
    seen: set[tuple[str, str]] = set()
    for e in edges:
        if e.relation in FORWARD_RELATIONS:
            pair = (e.from_id, e.to_id)
        elif e.relation in BACKWARD_RELATIONS:
            pair = (e.to_id, e.from_id)
        else:
            continue
        if pair[0] != pair[1] and pair[0] in names and pair[1] in names:
            seen.add(pair)
    counts = dict.fromkeys(names, 0)
    for pre, _ in seen:
        counts[pre] += 1
    return counts


async def revision_plan(
    db: AsyncSession, user_id: uuid.UUID, subject_id: uuid.UUID, budget_minutes: int
) -> dict[str, Any]:
    params = Params()
    graph = await load_subject_graph(db, user_id, subject_id, params)
    if is_enabled("learner_model.concept_forgetting", str(user_id)):
        # Replace the default forgetting time scale with the one the flashcard schedule implies.
        known = await concept_stabilities(db, user_id)
        graph.current.update(
            {c: replace(s, stability_days=known[c]) for c, s in graph.current.items() if c in known}
        )
    now = datetime.now(UTC)
    practised = {c for c, s in graph.current.items() if s.last_seen is not None}
    remembered, _ = rb2(
        {c: graph.current[c] for c in practised}, [], now, params
    )  # forgetting only
    deps = _dependents(graph.edges, practised)
    top = max(deps.values(), default=0)
    concepts = [
        RevisionConcept(
            c,
            0.3 + 0.7 * (deps[c] / top) if top else 0.5,
            remembered[c].mastery,
            0.0,  # unknown time: the lab's default minutes per concept
        )
        for c in sorted(practised)
    ]
    edges = [e for e in graph.edges if e.from_id in practised and e.to_id in practised]
    chosen = select(concepts, edges, float(budget_minutes), params)
    picks = list(chosen.picks)
    if is_enabled("practice.interleaving", str(user_id)):
        order = await reorder(
            db,
            user_id,
            [p.concept_id for p in picks],
            prereq_map(graph.edges, FORWARD_RELATIONS, BACKWARD_RELATIONS),
        )
        by_id = {p.concept_id: p for p in picks}
        picks = [by_id[c] for c in order]
    return {
        "budget_minutes": budget_minutes,
        "total_minutes": round(chosen.total_minutes, 1),
        "practised_concepts": len(practised),
        "items": [
            {
                "concept_id": p.concept_id,
                "name": graph.names[p.concept_id],
                "minutes": round(p.minutes, 1),
                "predicted_recall": round(remembered[p.concept_id].mastery, 3),
                "reason": p.reason,
                "why": why_for(
                    str(user_id),
                    "revision_pick",
                    {
                        "name": graph.names[p.concept_id],
                        "recall": remembered[p.concept_id].mastery,
                        "dependents": deps.get(p.concept_id, 0),
                    },
                ),
            }
            for p in picks
        ],
    }
