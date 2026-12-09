"""Pairs of concepts the learner tends to confuse.

A pair is shown only when the two concepts are similar in meaning (cosine similarity of their
embeddings, or an existing "contrasts with" link) AND the learner has made errors on both close in
time, with a minimum of evidence. Pure standard library; embeddings are passed in."""

from __future__ import annotations

import math
from collections import defaultdict
from collections.abc import Collection, Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta


@dataclass(frozen=True)
class Params:
    min_similarity: float = 0.75  # cosine similarity that makes two concepts "alike"
    min_errors: int = 2  # errors each concept needs before a pair is considered
    min_cooccur: int = 2  # times errors on both fell within the window
    window_hours: int = 24  # errors this close together count as happening together
    max_pairs: int = 5  # pairs shown at once


@dataclass(frozen=True)
class ConceptVector:
    concept_id: str
    vector: tuple[float, ...]


@dataclass(frozen=True)
class ErrorMark:
    concept_id: str
    at: datetime


@dataclass(frozen=True)
class ConfusablePair:
    a: str
    b: str
    similarity: float
    cooccur: int
    errors_a: int
    errors_b: int
    linked: bool  # the graph already marks them as contrasting
    score: float


def cosine(x: Sequence[float], y: Sequence[float]) -> float:
    if len(x) != len(y) or not x:
        return 0.0
    dot = sum(p * q for p, q in zip(x, y, strict=True))
    nx = math.sqrt(sum(p * p for p in x))
    ny = math.sqrt(sum(q * q for q in y))
    return dot / (nx * ny) if nx and ny else 0.0


def _cooccur(a: Sequence[datetime], b: Sequence[datetime], window: timedelta) -> int:
    """Errors on `a` that have an error on `b` within the window (each `a` error counted once)."""
    return sum(
        1 for t in a if any(abs((t - u).total_seconds()) <= window.total_seconds() for u in b)
    )


def find_confusable(
    vectors: Sequence[ConceptVector],
    errors: Sequence[ErrorMark],
    contrasts: Collection[tuple[str, str]] = (),
    params: Params | None = None,
) -> list[ConfusablePair]:
    params = params or Params()
    times: dict[str, list[datetime]] = defaultdict(list)
    for e in errors:
        times[e.concept_id].append(e.at)
    linked = {tuple(sorted(p)) for p in contrasts}
    eligible = [
        v
        for v in sorted(vectors, key=lambda v: v.concept_id)
        if len(times[v.concept_id]) >= params.min_errors
    ]
    window = timedelta(hours=params.window_hours)
    found: list[ConfusablePair] = []
    for i, va in enumerate(eligible):
        for vb in eligible[i + 1 :]:
            sim = cosine(va.vector, vb.vector)
            is_linked = (va.concept_id, vb.concept_id) in linked
            if sim < params.min_similarity and not is_linked:
                continue
            together = _cooccur(times[va.concept_id], times[vb.concept_id], window)
            if together < params.min_cooccur:
                continue
            found.append(
                ConfusablePair(
                    va.concept_id,
                    vb.concept_id,
                    sim,
                    together,
                    len(times[va.concept_id]),
                    len(times[vb.concept_id]),
                    is_linked,
                    max(sim, 0.0) * together / (together + 2),
                )
            )
    found.sort(key=lambda p: (-p.score, p.a, p.b))
    return found[: params.max_pairs]
