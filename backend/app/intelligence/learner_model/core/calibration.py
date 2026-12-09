"""Does the learner's stated confidence match how often they are right?

Each observation is one answer with a confidence tap (sure, unsure, guess) and whether it was
right. The Brier score compares the stated confidence, turned into a probability, with the outcome:
0 is perfect, 0.25 is what always saying "50-50" scores. Pure standard library."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Sequence
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Params:
    sure_p: float = 0.9  # chance a "sure" answer is taken to claim
    unsure_p: float = 0.6  # chance an "unsure" answer is taken to claim
    guess_p: float = 0.3  # chance a "guess" is taken to claim
    min_answers: int = 8  # tapped answers needed before anything is concluded
    min_sure: int = 5  # "sure" answers needed to judge over-confidence
    overconfident_wrong_rate: float = (
        0.35  # share of "sure" answers wrong that counts as over-confident
    )
    min_group: int = 5  # answers a confidence group needs for its own rate
    hidden_right_rate: float = 0.8  # share of "unsure" answers right that counts as under-confident


@dataclass(frozen=True)
class Obs:
    concept_id: str | None
    confidence: str  # "sure", "unsure" or "guess"
    correct: bool


@dataclass(frozen=True)
class ConceptCalibration:
    concept_id: str
    answers: int
    brier: float


@dataclass(frozen=True)
class Calibration:
    answers: int
    brier: float | None  # None until there are enough answers
    sure_wrong_rate: float | None
    unsure_right_rate: float | None
    overconfident: bool  # often sure and wrong: the tutor should give fewer direct answers
    underconfident: bool  # often unsure and right
    basis: str  # "history" or "too_little_data"
    concepts: tuple[ConceptCalibration, ...] = field(default_factory=tuple)


def _p(level: str, params: Params) -> float | None:
    return {"sure": params.sure_p, "unsure": params.unsure_p, "guess": params.guess_p}.get(level)


def _brier(items: Sequence[tuple[float, bool]]) -> float:
    return sum((p - (1.0 if ok else 0.0)) ** 2 for p, ok in items) / len(items)


def calibrate(observations: Sequence[Obs], params: Params | None = None) -> Calibration:
    params = params or Params()
    scored = [(p, o) for o in observations if (p := _p(o.confidence, params)) is not None]
    if len(scored) < params.min_answers:
        return Calibration(len(scored), None, None, None, False, False, "too_little_data")
    overall = _brier([(p, o.correct) for p, o in scored])
    sure = [o for _, o in scored if o.confidence == "sure"]
    unsure = [o for _, o in scored if o.confidence == "unsure"]
    sure_wrong = sum(1 for o in sure if not o.correct) / len(sure) if sure else None
    unsure_right = sum(1 for o in unsure if o.correct) / len(unsure) if unsure else None
    by_concept: dict[str, list[tuple[float, bool]]] = defaultdict(list)
    for p, o in scored:
        if o.concept_id:
            by_concept[o.concept_id].append((p, o.correct))
    concepts = tuple(
        sorted(
            (
                ConceptCalibration(c, len(v), _brier(v))
                for c, v in by_concept.items()
                if len(v) >= params.min_group
            ),
            key=lambda c: (-c.brier, c.concept_id),
        )
    )
    return Calibration(
        len(scored),
        overall,
        sure_wrong,
        unsure_right,
        len(sure) >= params.min_sure
        and sure_wrong is not None
        and sure_wrong >= params.overconfident_wrong_rate,
        len(unsure) >= params.min_group
        and unsure_right is not None
        and unsure_right >= params.hidden_right_rate,
        "history",
        concepts,
    )
