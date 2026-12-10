"""Forgetting per concept instead of per card.

Each card carries a stability (days until recall drops to 90%) and a last-review time. A concept's
stability is the mean of its cards' stabilities weighted by how often each card was reviewed, and
its predicted recall is the forgetting curve at the time since the concept was last reviewed.
Pure standard library; "now" is passed in."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class Params:
    curve_factor: float = 19 / 81  # forgetting curve constant: recall is 90% after one stability
    curve_power: float = -0.5  # curve steepness (the scheduler's power-law form)
    min_stability_days: float = 0.1  # floor so a brand-new card does not divide by zero
    max_stability_days: float = 3650.0  # ten years: a sanity cap


@dataclass(frozen=True)
class CardMemory:
    concept_id: str
    stability_days: float
    last_review_at: datetime
    repetitions: int  # reviews so far; the weight of this card


@dataclass(frozen=True)
class ConceptMemory:
    concept_id: str
    stability_days: float
    last_review_at: datetime
    recall: float  # predicted chance of recalling it now, 0 to 1
    cards: int


def recall_at(days: float, stability: float, params: Params) -> float:
    return float((1 + params.curve_factor * max(days, 0.0) / stability) ** params.curve_power)


def concept_memory(
    cards: Sequence[CardMemory], now: datetime, params: Params | None = None
) -> list[ConceptMemory]:
    """One row per concept that has at least one reviewed card, weakest recall first."""
    params = params or Params()
    groups: dict[str, list[CardMemory]] = defaultdict(list)
    for c in cards:
        groups[c.concept_id].append(c)
    out: list[ConceptMemory] = []
    for concept, items in groups.items():
        weights = [max(c.repetitions, 1) for c in items]
        stability = sum(
            max(params.min_stability_days, min(params.max_stability_days, c.stability_days)) * w
            for c, w in zip(items, weights, strict=True)
        ) / sum(weights)
        last = max(c.last_review_at for c in items)
        days = (now - last).total_seconds() / 86400
        out.append(
            ConceptMemory(concept, stability, last, recall_at(days, stability, params), len(items))
        )
    return sorted(out, key=lambda m: (m.recall, m.concept_id))
