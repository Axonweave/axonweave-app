"""Plans a guided revision session: about ten minutes of the notes that need review most.

Pure and deterministic. It adds no scoring of its own: topics are ordered by the same need measure
the overview uses (forgotten counts double, then shaky), and a weak note whose prerequisite is also
weak comes after that prerequisite, using the same direction rules as the recommendation engine
(`P PREREQUISITE_OF X`, or `X DEPENDS_ON P`, means P comes before X). Nothing here calls a model.
"""

from __future__ import annotations

import uuid
from collections.abc import Sequence
from dataclasses import dataclass

SESSION_MINUTES = 10
SECONDS_PER_NOTE = 30
MAX_SESSION_NOTES = SESSION_MINUTES * 60 // SECONDS_PER_NOTE


@dataclass(frozen=True)
class Candidate:
    note_id: uuid.UUID
    topic_id: uuid.UUID
    concept_id: uuid.UUID
    state: str  # "forgotten" or "shaky"
    topic_need: int
    sort_order: int


@dataclass(frozen=True)
class SessionItem:
    note_id: uuid.UUID
    topic_id: uuid.UUID
    reason: str  # "prerequisite" (a weak note depends on it) or "weak"


def plan_session(
    candidates: Sequence[Candidate],
    prerequisites: Sequence[tuple[uuid.UUID, uuid.UUID]],
    limit: int = MAX_SESSION_NOTES,
) -> list[SessionItem]:
    """`prerequisites` are (earlier concept, later concept) pairs from the graph."""
    base = sorted(
        candidates,
        key=lambda c: (
            -c.topic_need,
            str(c.topic_id),
            0 if c.state == "forgotten" else 1,
            c.sort_order,
            str(c.note_id),
        ),
    )
    rank = {c.note_id: i for i, c in enumerate(base)}
    by_concept = {c.concept_id: c for c in base}
    needs: dict[uuid.UUID, list[uuid.UUID]] = {c.note_id: [] for c in base}
    needed_by_weak: set[uuid.UUID] = set()
    for earlier, later in set(prerequisites):
        a, b = by_concept.get(earlier), by_concept.get(later)
        if a is None or b is None or a.note_id == b.note_id:
            continue
        needs[b.note_id].append(a.note_id)
        needed_by_weak.add(a.note_id)

    # Walk the notes in need order; before each one, place the weak notes it builds on.
    order: list[uuid.UUID] = []
    placed: set[uuid.UUID] = set()

    def place(note: uuid.UUID, path: frozenset[uuid.UUID]) -> None:
        if note in placed or note in path:  # already out, or a cycle: keep the base order
            return
        for pre in sorted(needs[note], key=lambda n: rank[n]):
            place(pre, path | {note})
        placed.add(note)
        order.append(note)

    for c in base:
        place(c.note_id, frozenset())

    topic_of = {c.note_id: c.topic_id for c in base}
    return [
        SessionItem(n, topic_of[n], "prerequisite" if n in needed_by_weak else "weak")
        for n in order[:limit]
    ]
