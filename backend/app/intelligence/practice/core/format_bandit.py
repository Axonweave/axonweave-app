"""Which study format (quiz, flashcards, rereading) works best for this learner? Thompson sampling.

Each trial is one session in a format and the share of later recall answers that were right (its
reward, between 0 and 1). Each format keeps a Beta(1 + reward, 1 + misses) belief; one draw per
format is taken and the highest wins, so better formats are suggested more often while the others
still get tried. Below a minimum number of rewarded trials the documented default is returned.
Draws are seeded, so the same learner on the same day sees the same suggestion."""

from __future__ import annotations

import random
from collections import defaultdict
from collections.abc import Sequence
from dataclasses import dataclass

FORMATS = ("quiz", "flashcards", "reread")


@dataclass(frozen=True)
class Params:
    min_trials: int = 5  # rewarded trials per format before the bandit is trusted
    default: str = "flashcards"  # suggested until there is enough history
    prior: float = 1.0  # Beta prior for each side


@dataclass(frozen=True)
class Trial:
    fmt: str
    reward: float  # 0..1: share of later answers that were correct


@dataclass(frozen=True)
class Suggestion:
    fmt: str
    basis: str  # "default" or "history"
    trials: dict[str, int]
    mean_reward: dict[str, float]


def suggest(trials: Sequence[Trial], seed: str, params: Params | None = None) -> Suggestion:
    p = params or Params()
    n: dict[str, int] = defaultdict(int)
    total: dict[str, float] = defaultdict(float)
    for t in trials:
        if t.fmt in FORMATS:
            n[t.fmt] += 1
            total[t.fmt] += max(0.0, min(1.0, t.reward))
    counts = {f: n[f] for f in FORMATS}
    means = {f: round(total[f] / n[f], 3) for f in FORMATS if n[f]}
    if any(counts[f] < p.min_trials for f in FORMATS):
        return Suggestion(p.default, "default", counts, means)
    rng = random.Random(seed)  # noqa: S311  (a seeded suggestion, not security)
    draws = {f: rng.betavariate(p.prior + total[f], p.prior + n[f] - total[f]) for f in FORMATS}
    return Suggestion(max(FORMATS, key=lambda f: (draws[f], f)), "history", counts, means)
