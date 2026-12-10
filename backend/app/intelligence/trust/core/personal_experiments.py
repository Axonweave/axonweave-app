"""Personal experiments: did a week without a feature change how much I remember? Pure.

Within one learner: recall accuracy in the week before (feature on) against the experiment week
(feature off). The difference gets a 95% interval (Newcombe's method from two Wilson intervals). The
verdict only says "better" or "worse" when the whole interval is on one side of zero, and says "not
enough answers" when either side is small. Never claims a cause: other things changed too."""

from __future__ import annotations

import math
from dataclasses import dataclass


@dataclass(frozen=True)
class Params:
    min_answers: int = 20  # answers needed in each week
    z: float = 1.96
    experiment_days: int = 7
    baseline_days: int = 7


# feature key -> (label, the flag it belongs to)
FEATURES: dict[str, tuple[str, str]] = {
    "try_first": ("the try-first hints in the tutor", "tutor_policy.try_first"),
}


@dataclass(frozen=True)
class Result:
    verdict: str  # "insufficient", "better_without", "worse_without" or "no_clear_difference"
    baseline_accuracy: float | None
    trial_accuracy: float | None
    difference: float | None  # trial minus baseline
    low: float | None
    high: float | None
    baseline_answers: int
    trial_answers: int
    note: str


def _wilson(k: int, n: int, z: float) -> tuple[float, float]:
    p = k / n
    d = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / d
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return centre - half, centre + half


def compare(
    baseline_correct: int,
    baseline_n: int,
    trial_correct: int,
    trial_n: int,
    params: Params | None = None,
) -> Result:
    p = params or Params()
    if baseline_n < p.min_answers or trial_n < p.min_answers:
        return Result(
            "insufficient",
            baseline_correct / baseline_n if baseline_n else None,
            trial_correct / trial_n if trial_n else None,
            None,
            None,
            None,
            baseline_n,
            trial_n,
            f"Not enough answers to say anything: you need at least {p.min_answers} in each week.",
        )
    p1, p2 = baseline_correct / baseline_n, trial_correct / trial_n
    l1, u1 = _wilson(baseline_correct, baseline_n, p.z)
    l2, u2 = _wilson(trial_correct, trial_n, p.z)
    diff = p2 - p1
    low = diff - math.sqrt((p2 - l2) ** 2 + (u1 - p1) ** 2)
    high = diff + math.sqrt((u2 - p2) ** 2 + (p1 - l1) ** 2)
    if low > 0:
        verdict, note = "better_without", "Your recall was higher in the week without it."
    elif high < 0:
        verdict, note = "worse_without", "Your recall was lower in the week without it."
    else:
        verdict, note = "no_clear_difference", "There is no clear difference between the weeks."
    note += (
        " This compares two weeks of one person; other things (workload, sleep, topics) changed"
        " too, so it does not prove the feature was the cause."
    )
    return Result(
        verdict,
        round(p1, 3),
        round(p2, 3),
        round(diff, 3),
        round(low, 3),
        round(high, 3),
        baseline_n,
        trial_n,
        note,
    )
