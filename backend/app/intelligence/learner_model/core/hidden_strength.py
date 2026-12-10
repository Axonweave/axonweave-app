"""Concepts where the learner feels unsure but is usually right. Pure standard library."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Sequence
from dataclasses import dataclass

from app.intelligence.learner_model.core.calibration import Obs


@dataclass(frozen=True)
class Params:
    min_low_answers: int = 4  # unsure or guess answers a concept needs before it can be flagged
    min_accuracy: float = 0.75  # share of those answers that were right
    max_shown: int = 5  # most strengths listed at once


@dataclass(frozen=True)
class Strength:
    concept_id: str
    low_confidence_answers: int
    correct: int

    @property
    def accuracy(self) -> float:
        return self.correct / self.low_confidence_answers


LOW = frozenset({"unsure", "guess"})


def find_hidden_strengths(
    observations: Sequence[Obs], params: Params | None = None
) -> list[Strength]:
    """Concepts with enough low-confidence answers that were mostly right, best first."""
    params = params or Params()
    seen: dict[str, list[bool]] = defaultdict(list)
    for o in observations:
        if o.concept_id and o.confidence in LOW:
            seen[o.concept_id].append(o.correct)
    found = [
        Strength(c, len(v), sum(v))
        for c, v in seen.items()
        if len(v) >= params.min_low_answers and sum(v) / len(v) >= params.min_accuracy
    ]
    found.sort(key=lambda s: (-s.accuracy, -s.low_confidence_answers, s.concept_id))
    return found[: params.max_shown]
