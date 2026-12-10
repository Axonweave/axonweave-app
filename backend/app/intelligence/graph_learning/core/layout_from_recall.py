"""Which Revision Studio board shape helps this learner recall most? Pure standard library.

A trial is one topic: its board shape at the time and the share of later recall answers on its
concepts that were right. For a topic whose rule-based layout is T, every shape the learner has seen
on topics of type T is an arm. Below a minimum number of trials the rule-based layout is kept; with
enough, a seeded Thompson draw picks the arm. The learner's own override always wins (applied by the
caller)."""

from __future__ import annotations

import random
from collections import defaultdict
from collections.abc import Sequence
from dataclasses import dataclass


@dataclass(frozen=True)
class Params:
    min_trials: int = 3  # rewarded trials an arm needs before it counts
    prior: float = 1.0


@dataclass(frozen=True)
class Trial:
    computed: str  # the rule-based layout of the topic (its type)
    shown: str  # the layout the learner actually had
    reward: float  # 0..1 share of later answers that were right


@dataclass(frozen=True)
class Choice:
    layout: str
    basis: str  # "default" or "history"
    trials: dict[str, int]


def choose(
    computed: str, trials: Sequence[Trial], seed: str, params: Params | None = None
) -> Choice:
    p = params or Params()
    n: dict[str, int] = defaultdict(int)
    total: dict[str, float] = defaultdict(float)
    for t in trials:
        if t.computed == computed:
            n[t.shown] += 1
            total[t.shown] += max(0.0, min(1.0, t.reward))
    counts = dict(n)
    arms = sorted(a for a in n if n[a] >= p.min_trials)
    # Compare at least two shapes, otherwise there is nothing learned to prefer.
    if len(arms) < 2 or computed not in arms:
        return Choice(computed, "default", counts)
    rng = random.Random(seed)  # noqa: S311  (a seeded suggestion, not security)
    draws = {a: rng.betavariate(p.prior + total[a], p.prior + n[a] - total[a]) for a in arms}
    return Choice(max(arms, key=lambda a: (draws[a], a)), "history", counts)
