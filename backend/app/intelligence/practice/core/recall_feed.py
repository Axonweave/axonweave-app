"""A finite feed of recall cards, ordered by forgetting risk, with a fixed stopping rule. Pure.

Cards the learner is most likely to have forgotten come first. The feed stops after a set number of
cards, so there is always an end: no infinite scroll, no refill."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass


@dataclass(frozen=True)
class Params:
    default_size: int = 10
    max_size: int = 20
    unknown_recall: float = 0.5  # recall assumed for a card with no estimate yet


@dataclass(frozen=True)
class Candidate:
    card_id: str
    recall: float | None  # predicted chance of recalling now, None when unknown


def size_for(requested: int | None, params: Params | None = None) -> int:
    p = params or Params()
    return max(1, min(requested or p.default_size, p.max_size))


def order(cands: Sequence[Candidate], size: int, params: Params | None = None) -> list[str]:
    """Card ids, lowest predicted recall first (ties by id), cut at `size`."""
    p = params or Params()
    ranked = sorted(
        cands, key=lambda c: (p.unknown_recall if c.recall is None else c.recall, c.card_id)
    )
    return [c.card_id for c in ranked[:size]]
