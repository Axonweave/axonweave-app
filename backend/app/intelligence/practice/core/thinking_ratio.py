"""How much of a tutor conversation the learner wrote versus the AI. Counts only.

The ratio is learner characters over all characters. It describes who did the work, it is not a
grade: a long explanation from the tutor is not "bad". Pure standard library."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Params:
    min_chars: int = 400  # total characters needed before a meter is shown
    low: float = 0.1  # below this the AI did nearly all the writing
    high: float = 0.4  # above this the learner did a large share


@dataclass(frozen=True)
class Meter:
    learner_chars: int
    ai_chars: int
    ratio: float | None  # learner share 0 to 1, None while there is too little to show
    band: str  # "too_little", "mostly_ai", "mixed" or "mostly_you"


def meter(learner_chars: int, ai_chars: int, params: Params | None = None) -> Meter:
    p = params or Params()
    learner, ai = max(learner_chars, 0), max(ai_chars, 0)
    total = learner + ai
    if total < p.min_chars:
        return Meter(learner, ai, None, "too_little")
    ratio = learner / total
    band = "mostly_ai" if ratio < p.low else "mostly_you" if ratio > p.high else "mixed"
    return Meter(learner, ai, ratio, band)
