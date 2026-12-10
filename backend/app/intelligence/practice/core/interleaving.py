"""Mix topics for simple material, keep blocks for complex material.

A concept is complex when it rests on many prerequisites or a deep chain of them. Complex concepts
keep their place in the list (so a topic stays together); simple ones are re-ordered among their own
slots so neighbouring items come from different groups. Pure standard library."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Mapping, Sequence
from dataclasses import dataclass


@dataclass(frozen=True)
class Params:
    complex_prereqs: int = 4  # this many (transitive) prerequisites makes a concept complex
    complex_depth: int = 3  # a prerequisite chain this long makes a concept complex


@dataclass(frozen=True)
class Item:
    concept_id: str
    group: str  # what "the same topic" means: normally the chapter


def complexity(concept_id: str, prereqs: Mapping[str, Sequence[str]]) -> tuple[int, int]:
    """(transitive prerequisite count, longest prerequisite chain). Cycles are cut safely."""
    seen: set[str] = set()
    depth_memo: dict[str, int] = {}

    def depth(c: str, path: frozenset[str]) -> int:
        if c in depth_memo:
            return depth_memo[c]
        best = 0
        for p in prereqs.get(c, ()):
            if p in path:
                continue
            seen.add(p)
            best = max(best, 1 + depth(p, path | {c}))
        depth_memo[c] = best
        return best

    d = depth(concept_id, frozenset())
    seen.discard(concept_id)
    return len(seen), d


def is_complex(concept_id: str, prereqs: Mapping[str, Sequence[str]], p: Params) -> bool:
    count, depth = complexity(concept_id, prereqs)
    return count >= p.complex_prereqs or depth >= p.complex_depth


def interleave(
    items: Sequence[Item], prereqs: Mapping[str, Sequence[str]], params: Params | None = None
) -> list[str]:
    """Concept ids in the new order. Complex concepts stay where they were; the simple ones are
    shuffled among their own positions so consecutive items come from different groups."""
    p = params or Params()
    slots = [i for i, it in enumerate(items) if not is_complex(it.concept_id, prereqs, p)]
    queues: dict[str, list[Item]] = defaultdict(list)
    for i in slots:
        queues[items[i].group].append(items[i])
    order = list(queues)  # groups in order of first appearance
    mixed: list[Item] = []
    while any(queues[g] for g in order):
        for g in order:
            if queues[g]:
                mixed.append(queues[g].pop(0))
    out = [it.concept_id for it in items]
    for slot, it in zip(slots, mixed, strict=True):
        out[slot] = it.concept_id
    return out
