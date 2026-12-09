"""I-15: Elo difficulty and ability ratings. Pure.

Each question (item) has a difficulty rating and each learner has an ability rating per topic.
After every answer both move, like chess ratings, so difficulty comes from real use and not from
a language model's guess.

- expected(ability, difficulty) is logistic: 1 / (1 + 10 ** ((difficulty - ability) / elo_scale)).
- update() moves ability up and difficulty down by `K * (score - expected)`. The step K starts at
  `k_start` and shrinks towards `k_min` as `exp(-answers / k_decay_answers)`; the item and the
  learner each use their own count of answers so far. A correct answer that used a hint earns
  only `1 - hint_credit_penalty` of a point. Ratings stay within `max_rating_drift` of
  `initial_rating`.
- run_events() replays attempts in time order (ties by learner id, then item id).
- pick_next() picks the item whose expected success is closest to the target (the "desirable
  difficulty" zone), ties by item id.

The lab's `Event` has no item id, so this module takes its own `Attempt`; a later adapter maps real
rows to it.
"""

from __future__ import annotations

import math
from collections import defaultdict
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime

from .contracts import Params


@dataclass(frozen=True)
class Attempt:
    learner_id: str
    topic: str
    item_id: str
    correct: bool
    at: datetime
    hints_used: int = 0


def expected(ability: float, difficulty: float, params: Params) -> float:
    """Chance that someone of `ability` answers an item of `difficulty` correctly."""
    return 1.0 / (1.0 + math.pow(10.0, (difficulty - ability) / params.elo_scale))


def _k(answers_so_far: int, params: Params) -> float:
    shrink = math.exp(-answers_so_far / params.k_decay_answers)
    return params.k_min + (params.k_start - params.k_min) * shrink


def _bound(rating: float, params: Params) -> float:
    low = params.initial_rating - params.max_rating_drift
    high = params.initial_rating + params.max_rating_drift
    return max(low, min(high, rating))


def update(
    ability: float,
    difficulty: float,
    correct: bool,
    answers_so_far_for_item: int,
    answers_so_far_for_learner: int,
    params: Params,
    hints_used: int = 0,
) -> tuple[float, float]:
    """New (ability, difficulty) after one answer."""
    score = 0.0
    if correct:
        score = 1.0 - (params.hint_credit_penalty if hints_used > 0 else 0.0)
    surprise = score - expected(ability, difficulty, params)
    new_ability = ability + _k(answers_so_far_for_learner, params) * surprise
    new_difficulty = difficulty - _k(answers_so_far_for_item, params) * surprise
    return _bound(new_ability, params), _bound(new_difficulty, params)


def run_events(
    attempts: Sequence[Attempt],
    initial_difficulty_by_item: Mapping[str, float],
    params: Params,
) -> tuple[dict[tuple[str, str], float], dict[str, float]]:
    """(ability by (learner, topic), difficulty by item) after replaying every attempt."""
    ability: dict[tuple[str, str], float] = {}
    difficulty: dict[str, float] = dict(initial_difficulty_by_item)
    item_counts: dict[str, int] = defaultdict(int)
    learner_counts: dict[tuple[str, str], int] = defaultdict(int)
    for a in sorted(attempts, key=lambda x: (x.at, x.learner_id, x.item_id)):
        key = (a.learner_id, a.topic)
        new_ability, new_difficulty = update(
            ability.get(key, params.initial_rating),
            difficulty.get(a.item_id, params.initial_rating),
            a.correct,
            item_counts[a.item_id],
            learner_counts[key],
            params,
            a.hints_used,
        )
        ability[key] = new_ability
        difficulty[a.item_id] = new_difficulty
        item_counts[a.item_id] += 1
        learner_counts[key] += 1
    return ability, difficulty


def pick_next(
    ability: float,
    candidates: Mapping[str, float],
    target_success: float,
    params: Params,
) -> str:
    """The candidate item (id -> difficulty) whose expected success is closest to the target."""
    if not candidates:
        raise ValueError("no candidate items")
    return min(
        sorted(candidates),
        key=lambda item: abs(expected(ability, candidates[item], params) - target_success),
    )


# ── simulation ───────────────────────────────────────────────────────────────

SIM_SEED = 1
ITEMS_PER_TOPIC = 12
TRUE_DIFFICULTY_SD = 200.0  # spread of the hidden item difficulties, in rating points
RATING_PER_SKILL = 800.0  # rating points per unit of hidden skill (0 to 1)
ANSWERS_PER_ITEM = (10, 30, 100)
PICK_TOLERANCE = 0.1  # "lands within 0.1 of the target success rate"


def _ranks(values: Sequence[float]) -> list[float]:
    """1-based ranks, ties share their average rank."""
    order = sorted(range(len(values)), key=lambda i: values[i])
    ranks = [0.0] * len(values)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and values[order[j + 1]] == values[order[i]]:
            j += 1
        average = (i + j) / 2.0 + 1.0
        for k in range(i, j + 1):
            ranks[order[k]] = average
        i = j + 1
    return ranks


def spearman(xs: Sequence[float], ys: Sequence[float]) -> float:
    """Rank correlation, standard library only."""
    rx, ry = _ranks(xs), _ranks(ys)
    mx, my = sum(rx) / len(rx), sum(ry) / len(ry)
    cov = sum((a - mx) * (b - my) for a, b in zip(rx, ry, strict=True))
    sx = math.sqrt(sum((a - mx) ** 2 for a in rx))
    sy = math.sqrt(sum((b - my) ** 2 for b in ry))
    return cov / (sx * sy) if sx > 0 and sy > 0 else 0.0


def simulate(seed: int = SIM_SEED, fast: bool = False) -> dict[str, object]:
    import random
    from datetime import timedelta

    from ..sim.generate import generate_world, learner_count

    params = Params()
    world = generate_world(seed, learner_count(fast))
    rng = random.Random(seed)  # noqa: S311  (seeded fake data, not security)
    topics = sorted({c.topic for c in world.concepts})
    learners = [x.learner_id for x in world.learners]

    true_ability: dict[tuple[str, str], float] = {}
    for lid in learners:
        for topic in topics:
            skills = [
                world.truth.skill[lid][c.concept_id] for c in world.concepts if c.topic == topic
            ]
            true_ability[(lid, topic)] = params.initial_rating + RATING_PER_SKILL * (
                sum(skills) / len(skills) - 0.5
            )
    items = [(f"{t}-{i}", t) for t in topics for i in range(ITEMS_PER_TOPIC)]
    true_difficulty = {
        item: params.initial_rating + rng.gauss(0.0, TRUE_DIFFICULTY_SD) for item, _ in items
    }
    topic_of = dict(items)

    print(f"I-15 Elo (fake data, seed {seed}, {len(items)} items, {len(learners)} learners)")
    print(f"  {'answers/item':>12} {'Spearman':>9} {'pick within 0.1':>16} {'random pick':>12}")
    out: dict[str, object] = {}
    for per_item in ANSWERS_PER_ITEM:
        pairs = [(item, n) for item, _ in items for n in range(per_item)]
        rng.shuffle(pairs)
        attempts: list[Attempt] = []
        for index, (item, _) in enumerate(pairs):
            lid = rng.choice(learners)
            topic = topic_of[item]
            p = expected(true_ability[(lid, topic)], true_difficulty[item], params)
            attempts.append(
                Attempt(
                    lid,
                    topic,
                    item,
                    rng.random() < p,
                    world.start + timedelta(seconds=index),
                )
            )
        ability, difficulty = run_events(attempts, {}, params)
        names = [item for item, _ in items]
        rho = spearman([difficulty[n] for n in names], [true_difficulty[n] for n in names])

        chosen = baseline = trials = 0.0
        for lid in learners:
            for topic in topics:
                key = (lid, topic)
                if key not in ability:
                    continue
                pool = {n: difficulty[n] for n in names if topic_of[n] == topic}
                pick = pick_next(ability[key], pool, params.target_success, params)
                rand = rng.choice(sorted(pool))
                for item, slot in ((pick, 0), (rand, 1)):
                    true_p = expected(true_ability[key], true_difficulty[item], params)
                    hit = abs(true_p - params.target_success) <= PICK_TOLERANCE
                    if slot == 0:
                        chosen += hit
                    else:
                        baseline += hit
                trials += 1
        print(f"  {per_item:>12} {rho:>9.3f} {chosen / trials:>16.1%} {baseline / trials:>12.1%}")
        out[f"{per_item}_answers_per_item"] = {
            "spearman": round(rho, 3),
            "pick_within_0.1": round(chosen / trials, 3),
            "random_within_0.1": round(baseline / trials, 3),
        }
    return out
