"""Timed, low-stakes rehearsal drawn from the cards the learner is weakest on. Pure.

The set size follows from the minutes chosen. The debrief is calm: it names what to look at again
and never grades the learner as a person."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass


@dataclass(frozen=True)
class Params:
    seconds_per_card: int = 45
    min_minutes: int = 5
    max_minutes: int = 30
    default_minutes: int = 10
    max_weak_recall: float = 0.85  # cards predicted above this are not "weak"


@dataclass(frozen=True)
class Candidate:
    card_id: str
    recall: float


def minutes_for(requested: int | None, params: Params | None = None) -> int:
    p = params or Params()
    return max(p.min_minutes, min(requested or p.default_minutes, p.max_minutes))


def size_for(minutes: int, params: Params | None = None) -> int:
    p = params or Params()
    return max(1, minutes * 60 // p.seconds_per_card)


def weakest(cands: Sequence[Candidate], size: int, params: Params | None = None) -> list[str]:
    p = params or Params()
    weak = [c for c in cands if c.recall <= p.max_weak_recall]
    return [c.card_id for c in sorted(weak, key=lambda c: (c.recall, c.card_id))[:size]]


def debrief(total: int, got: int, unanswered: int) -> str:
    if total == 0:
        return "Nothing to rehearse yet."
    if got == total:
        return "You recalled every card under the clock. A calm pace is working."
    left = total - got
    tail = f" {unanswered} ran out of time; that is normal under a clock." if unanswered else ""
    return f"You recalled {got} of {total}. {left} are worth another look, without any rush.{tail}"
