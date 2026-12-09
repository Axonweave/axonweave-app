"""Re-rank retrieved passages by relevance times the learner's need. Pure standard library.

A passage that covers concepts the learner is weak on (low mastery) moves up, so the answer cites
the earlier passage that fills a gap. Relevance is the passage's rank in the original order; need
is how weak the weakest concept in it is. Nothing is added or removed, only reordered."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass


@dataclass(frozen=True)
class Params:
    weak_below: float = 0.5  # mastery under this counts as a gap
    boost: float = 0.6  # how much a full gap multiplies a passage's relevance
    rrf_k: float = 60.0  # rank smoothing, as in the retriever


def need(mastery: Sequence[float], params: Params | None = None) -> float:
    """0 (no gap) to 1 (a concept the learner has not grasped at all) for one passage."""
    p = params or Params()
    gaps = [(p.weak_below - m) / p.weak_below for m in mastery if m < p.weak_below]
    return max(gaps) if gaps else 0.0


def rerank(
    ids: Sequence[str], mastery_by_id: Mapping[str, Sequence[float]], params: Params | None = None
) -> list[str]:
    """`ids` in the original (relevance) order; returns the same ids, reordered."""
    p = params or Params()

    def score(item: tuple[int, str]) -> tuple[float, int]:
        rank, cid = item
        relevance = 1.0 / (p.rrf_k + rank + 1)
        return (-relevance * (1.0 + p.boost * need(mastery_by_id.get(cid, ()), p)), rank)

    return [cid for _, cid in sorted(enumerate(ids), key=score)]
