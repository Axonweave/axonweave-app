"""Slow-but-correct answers count as shaky.

Compares each correct answer's latency with the learner's own median for that concept (or their
overall median when the concept has too few answers). Pure standard library; no database."""

from __future__ import annotations

import statistics
from collections import defaultdict
from collections.abc import Sequence
from dataclasses import dataclass


@dataclass(frozen=True)
class Params:
    min_answers: int = 5  # answers a concept needs before its own median is used
    shaky_ratio: float = 1.5  # a correct answer this many times slower than usual is "slow"
    shaky_share: float = 0.4  # share of correct answers that are slow for a concept to be shaky
    min_correct: int = 3  # correct answers a concept needs before it can be called shaky
    evidence_weight: float = 0.3  # how strongly mastery should count this (low on purpose)


@dataclass(frozen=True)
class Answer:
    concept_id: str
    correct: bool
    latency_ms: int


@dataclass(frozen=True)
class ConceptTiming:
    concept_id: str
    answers: int
    median_ms: float
    slow_correct: int
    correct: int
    shaky: bool
    basis: str  # "concept" or "overall": which median the answers were compared with


def find_shaky(answers: Sequence[Answer], params: Params | None = None) -> list[ConceptTiming]:
    """One row per concept, shakiest first. Empty when there are no answers."""
    params = params or Params()
    if not answers:
        return []
    overall = statistics.median(a.latency_ms for a in answers)
    by_concept: dict[str, list[Answer]] = defaultdict(list)
    for a in answers:
        by_concept[a.concept_id].append(a)
    rows: list[ConceptTiming] = []
    for concept, items in by_concept.items():
        own = len(items) >= params.min_answers
        median = float(statistics.median(a.latency_ms for a in items)) if own else float(overall)
        right = [a for a in items if a.correct]
        slow = sum(1 for a in right if median > 0 and a.latency_ms > params.shaky_ratio * median)
        shaky = len(right) >= params.min_correct and slow / len(right) >= params.shaky_share
        rows.append(
            ConceptTiming(
                concept,
                len(items),
                median,
                slow,
                len(right),
                shaky,
                "concept" if own else "overall",
            )
        )
    return sorted(
        rows, key=lambda r: (not r.shaky, -(r.slow_correct / max(r.correct, 1)), r.concept_id)
    )
