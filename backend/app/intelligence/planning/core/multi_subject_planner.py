"""Split a week's study minutes across subjects. Greedy by gain per minute. Pure standard library.

Each subject offers chunks of study time. A chunk's gain is the readiness it adds (one topic out of
all topics) times an urgency factor that grows as the exam gets closer. A subject can only absorb
the minutes its topics need. Chunks are handed out best first until the week's minutes run out."""

from __future__ import annotations

import heapq
from collections.abc import Sequence
from dataclasses import dataclass


@dataclass(frozen=True)
class Params:
    chunk_minutes: int = 10  # the size of one hand-out (also the time to fix one topic)
    urgency_days: float = 14.0  # urgency = 1 + urgency_days / days_left
    min_week_minutes: int = 30
    max_week_minutes: int = 2400


@dataclass(frozen=True)
class SubjectNeed:
    subject_id: str
    name: str
    topics: int  # all topics of the subject
    topics_to_fix: int  # topics not ready on exam day without study
    days_left: int


@dataclass(frozen=True)
class Slice:
    subject_id: str
    name: str
    minutes: int
    topics: int  # topics this time can cover
    days_left: int


def plan(
    needs: Sequence[SubjectNeed], week_minutes: int, params: Params | None = None
) -> list[Slice]:
    p = params or Params()
    minutes = max(p.min_week_minutes, min(p.max_week_minutes, week_minutes))
    chunks = minutes // p.chunk_minutes
    given = {n.subject_id: 0 for n in needs}
    heap: list[tuple[float, str]] = []
    by_id = {n.subject_id: n for n in needs}

    def gain(n: SubjectNeed) -> float:
        return (1.0 / max(1, n.topics)) * (1.0 + p.urgency_days / max(1, n.days_left))

    for n in needs:
        if n.topics_to_fix > 0:
            heapq.heappush(heap, (-gain(n), n.subject_id))
    while chunks > 0 and heap:
        _, sid = heapq.heappop(heap)
        given[sid] += 1
        chunks -= 1
        if given[sid] < by_id[sid].topics_to_fix:  # it can still absorb more
            heapq.heappush(heap, (-gain(by_id[sid]), sid))
    return [
        Slice(
            n.subject_id,
            n.name,
            given[n.subject_id] * p.chunk_minutes,
            given[n.subject_id],
            n.days_left,
        )
        for n in sorted(needs, key=lambda n: (n.days_left, n.name))
        if given[n.subject_id] > 0
    ]
