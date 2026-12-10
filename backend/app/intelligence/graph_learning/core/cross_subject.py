"""Rank concepts of other subjects that look related to this one. Pure standard library.

Candidates come from the nearest passages (by embedding) to this concept's own source passages; each
candidate is a concept whose verified source quote sits in one of those passages. This keeps the
best match per concept, drops weak ones and limits the list. Suggestions only."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass


@dataclass(frozen=True)
class Params:
    min_similarity: float = 0.6
    limit: int = 5


@dataclass(frozen=True)
class Candidate:
    concept_id: str
    subject_id: str
    similarity: float  # cosine similarity, 0..1
    quote: str  # the other concept's verified source quote


def rank(
    cands: Sequence[Candidate], own_subject: str, params: Params | None = None
) -> list[Candidate]:
    p = params or Params()
    best: dict[str, Candidate] = {}
    for c in cands:
        if c.subject_id == own_subject or c.similarity < p.min_similarity or not c.quote:
            continue
        if c.concept_id not in best or c.similarity > best[c.concept_id].similarity:
            best[c.concept_id] = c
    ordered = sorted(best.values(), key=lambda c: (-c.similarity, c.concept_id))
    return ordered[: p.limit]
