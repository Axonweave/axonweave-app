"""I-31: time-budgeted revision map. "I have 45 minutes before the exam. What should I revise?"
Pure.

Pick the concepts that give the most expected score for the time available, using the knowledge
graph so that revising one concept also helps its close neighbours.

Inputs: concepts with importance (0 to 1), predicted_recall (0 to 1) and minutes_to_revise;
edges with text_confidence; a budget in minutes; params.

Algorithm:
1. weight(c) = importance(c) * (1 - predicted_recall(c)): how much a concept is worth revising.
2. cover(c, S): how well a set S covers concept c. 1.0 if c is in S. Otherwise the best over picks
   s in S of `hop_coverage ** hops * (product of text_confidence along the path)`, over paths of
   at most `max_hops` hops (links are followed in both directions and any relation counts);
   0 when unreachable.
3. objective f(S) = sum over concepts of weight(c) * cover(c, S). It is monotone and submodular.
4. Greedy: repeatedly add the concept with the highest marginal_gain / minutes_to_revise that
   still fits in the budget, stopping when nothing fits or nothing adds value. Also compare with
   the single best item that fits and return whichever scores higher (the standard fix that keeps
   a constant-factor guarantee for budget-constrained greedy). Ties go to the smaller concept id.
5. The final picks are ordered so prerequisites come before what depends on them where possible
   (PREREQUISITE_OF, DEPENDS_ON, IS_A, PART_OF, as in the other lab modules); a cycle falls back
   to pick order.

Baselines in this file: random_pick, highest_importance, lowest_mastery (lowest predicted recall).
They fill the budget in their own order and are scored with the same objective.
"""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from .contracts import Edge, Params

FORWARD_RELATIONS = frozenset({"PREREQUISITE_OF"})  # from_id is the prerequisite of to_id
BACKWARD_RELATIONS = frozenset({"DEPENDS_ON", "IS_A", "PART_OF"})  # to_id is the prerequisite

Coverage = dict[str, dict[str, float]]  # pick -> concept -> how well revising the pick covers it


@dataclass(frozen=True)
class RevisionConcept:
    concept_id: str
    importance: float  # 0 to 1
    predicted_recall: float  # 0 to 1
    minutes_to_revise: float


@dataclass(frozen=True)
class Pick:
    concept_id: str
    minutes: float
    marginal_gain: float  # gain in the objective when this pick was added
    reason: str


@dataclass(frozen=True)
class Selection:
    concept_ids: tuple[str, ...]  # in the order to revise them
    total_minutes: float
    expected_gain: float  # the objective f(S)
    picks: tuple[Pick, ...]  # same order as concept_ids


def weight(c: RevisionConcept) -> float:
    return c.importance * (1.0 - c.predicted_recall)


def _minutes(c: RevisionConcept, params: Params) -> float:
    return c.minutes_to_revise if c.minutes_to_revise > 0 else params.minutes_per_concept


def coverage_matrix(concept_ids: Sequence[str], edges: Sequence[Edge], params: Params) -> Coverage:
    """Best `hop_coverage ** hops * confidence` between every pair, over short undirected paths."""
    known = set(concept_ids)
    near: dict[str, dict[str, float]] = {c: {} for c in concept_ids}
    for e in edges:
        if e.from_id == e.to_id or e.from_id not in known or e.to_id not in known:
            continue
        for a, b in ((e.from_id, e.to_id), (e.to_id, e.from_id)):
            near[a][b] = max(near[a].get(b, 0.0), e.text_confidence)

    return {start: _best_from(start, near, params) for start in concept_ids}


def _walk(
    node: str,
    path: frozenset[str],
    product: float,
    hops: int,
    near: Mapping[str, Mapping[str, float]],
    params: Params,
    best: dict[str, float],
) -> None:
    if hops >= params.max_hops:
        return
    for nxt in sorted(near[node]):
        if nxt in path:
            continue
        new_product = product * near[node][nxt]
        value = math.pow(params.hop_coverage, hops + 1) * new_product
        if value > best.get(nxt, 0.0):
            best[nxt] = value
        _walk(nxt, path | {nxt}, new_product, hops + 1, near, params, best)


def _best_from(
    start: str, near: Mapping[str, Mapping[str, float]], params: Params
) -> dict[str, float]:
    best = {start: 1.0}
    _walk(start, frozenset({start}), 1.0, 0, near, params, best)
    return best


def _prerequisite_pairs(edges: Sequence[Edge], known: set[str]) -> set[tuple[str, str]]:
    pairs: set[tuple[str, str]] = set()
    for e in edges:
        if e.relation in FORWARD_RELATIONS:
            pre, con = e.from_id, e.to_id
        elif e.relation in BACKWARD_RELATIONS:
            pre, con = e.to_id, e.from_id
        else:
            continue
        if pre != con and pre in known and con in known:
            pairs.add((pre, con))
    return pairs


def _prerequisites_first(order: Sequence[str], edges: Sequence[Edge]) -> list[str]:
    """Reorder `order` so a prerequisite comes before what depends on it; ties keep `order`."""
    chosen = set(order)
    pairs = _prerequisite_pairs(edges, chosen)
    waiting = {c: {a for a, b in pairs if b == c} for c in order}
    out: list[str] = []
    left = list(order)
    while left:
        ready = [c for c in left if not (waiting[c] - set(out))]
        pick = ready[0] if ready else left[0]  # a cycle: keep the original order
        out.append(pick)
        left.remove(pick)
    return out


def _score_in_order(
    ids: Sequence[str],
    by_id: Mapping[str, RevisionConcept],
    cov: Coverage,
    params: Params,
    reasons: Mapping[str, str] | None = None,
) -> Selection:
    """A Selection for picks added in this order: marginal gains computed along the way."""
    weights = {c: weight(v) for c, v in by_id.items()}
    best = dict.fromkeys(by_id, 0.0)
    picks: list[Pick] = []
    total = 0.0
    for cid in ids:
        gain = 0.0
        helped = 0
        for c, value in cov[cid].items():
            if value > best[c]:
                gain += weights[c] * (value - best[c])
                best[c] = value
                helped += c != cid
        minutes = _minutes(by_id[cid], params)
        total += gain
        text = (reasons or {}).get(cid) or (
            f"worth {gain:.2f} for {minutes:.0f} min"
            + (
                f"; also helps {helped} related concept{'s' if helped != 1 else ''}"
                if helped
                else ""
            )
        )
        picks.append(Pick(cid, minutes, gain, text))
    return Selection(tuple(ids), sum(p.minutes for p in picks), total, tuple(picks))


def select(
    concepts: Sequence[RevisionConcept],
    edges: Sequence[Edge],
    budget_minutes: float,
    params: Params,
    coverage: Coverage | None = None,
) -> Selection:
    """The graph-aware greedy selection."""
    by_id = {c.concept_id: c for c in concepts}
    ids = sorted(by_id)
    cov = coverage if coverage is not None else coverage_matrix(ids, edges, params)
    weights = {c: weight(v) for c, v in by_id.items()}
    minutes = {c: _minutes(v, params) for c, v in by_id.items()}

    best = dict.fromkeys(ids, 0.0)
    chosen: list[str] = []
    remaining = budget_minutes
    while True:
        top_id: str | None = None
        top_ratio = 0.0
        for cid in ids:
            if cid in chosen or minutes[cid] > remaining:
                continue
            gain = sum(weights[c] * max(0.0, v - best[c]) for c, v in cov[cid].items())
            ratio = gain / minutes[cid]
            if ratio > top_ratio:
                top_id, top_ratio = cid, ratio
        if top_id is None:
            break
        chosen.append(top_id)
        remaining -= minutes[top_id]
        for c, v in cov[top_id].items():
            best[c] = max(best[c], v)
    greedy = _score_in_order(chosen, by_id, cov, params)

    singles = [
        (sum(weights[c] * v for c, v in cov[cid].items()), cid)
        for cid in ids
        if minutes[cid] <= budget_minutes
    ]
    result = greedy
    if singles:
        best_single = max(sorted(singles, key=lambda t: t[1]), key=lambda t: t[0])
        if best_single[0] > greedy.expected_gain:
            result = _score_in_order([best_single[1]], by_id, cov, params)
    ordered = _prerequisites_first(result.concept_ids, edges)
    by_pick = {p.concept_id: p for p in result.picks}
    return Selection(
        tuple(ordered),
        result.total_minutes,
        result.expected_gain,
        tuple(by_pick[c] for c in ordered),
    )


def _fill(
    order: Sequence[str],
    by_id: Mapping[str, RevisionConcept],
    budget: float,
    cov: Coverage,
    params: Params,
    why: Mapping[str, str],
) -> Selection:
    """Add concepts in `order` while they fit (skipping ones that do not)."""
    chosen: list[str] = []
    remaining = budget
    for cid in order:
        m = _minutes(by_id[cid], params)
        if m <= remaining:
            chosen.append(cid)
            remaining -= m
    return _score_in_order(chosen, by_id, cov, params, why)


def _prepare(
    concepts: Sequence[RevisionConcept],
    edges: Sequence[Edge],
    params: Params,
    coverage: Coverage | None,
) -> tuple[dict[str, RevisionConcept], Coverage]:
    by_id = {c.concept_id: c for c in concepts}
    return by_id, coverage if coverage is not None else coverage_matrix(
        sorted(by_id), edges, params
    )


def random_pick(
    concepts: Sequence[RevisionConcept],
    edges: Sequence[Edge],
    budget_minutes: float,
    params: Params,
    seed: int = 0,
    coverage: Coverage | None = None,
) -> Selection:
    import random

    by_id, cov = _prepare(concepts, edges, params, coverage)
    order = sorted(by_id)
    random.Random(seed).shuffle(order)  # noqa: S311  (seeded, deterministic, not security)
    return _fill(order, by_id, budget_minutes, cov, params, dict.fromkeys(order, "random pick"))


def highest_importance(
    concepts: Sequence[RevisionConcept],
    edges: Sequence[Edge],
    budget_minutes: float,
    params: Params,
    coverage: Coverage | None = None,
) -> Selection:
    by_id, cov = _prepare(concepts, edges, params, coverage)
    order = sorted(by_id, key=lambda c: (-by_id[c].importance, c))
    why = {c: f"importance {by_id[c].importance:.2f}" for c in order}
    return _fill(order, by_id, budget_minutes, cov, params, why)


def lowest_mastery(
    concepts: Sequence[RevisionConcept],
    edges: Sequence[Edge],
    budget_minutes: float,
    params: Params,
    coverage: Coverage | None = None,
) -> Selection:
    by_id, cov = _prepare(concepts, edges, params, coverage)
    order = sorted(by_id, key=lambda c: (by_id[c].predicted_recall, c))
    why = {c: f"predicted recall {by_id[c].predicted_recall:.2f}" for c in order}
    return _fill(order, by_id, budget_minutes, cov, params, why)


# ── simulation ───────────────────────────────────────────────────────────────

SIM_SEED = 1
SEEDS = tuple(range(1, 6))  # fake worlds (their count; the first seed comes from --seed)
FAST_WORLDS = 2  # worlds in a --fast run
BUDGETS = (15, 30, 45, 90)  # minutes
EXAM_SIZE = 12  # concepts in the fake exam
REVISED_RECALL = 0.95  # hidden recall of a concept after it is revised directly
RECALL_NOISE_SD = 0.15  # error in the recall the system believes (it never sees the truth)
MIN_IMPORTANCE = 0.3  # importance of a concept with no links
MINUTES_BASE = 0.5  # revision minutes scale = minutes_per_concept * (base + forgotten share)
METHODS = ("graph greedy", "random", "highest importance", "lowest recall")


def _exam_score(
    sel: Selection, exam: Sequence[str], hidden: Mapping[str, float], true_cov: Coverage
) -> float:
    """Hidden recall over the exam concepts after revising `sel`: a picked concept rises to
    REVISED_RECALL, a covered neighbour rises by its hidden coverage of that gap."""
    total = 0.0
    for c in exam:
        after = hidden[c]
        for s in sel.concept_ids:
            lift = 1.0 if s == c else true_cov[s].get(c, 0.0)
            after = max(after, hidden[c] + lift * (REVISED_RECALL - hidden[c]))
        total += after
    return total


def _standard_error(values: Sequence[float]) -> float:
    n = len(values)
    if n < 2:
        return 0.0
    mean = sum(values) / n
    return math.sqrt(sum((v - mean) ** 2 for v in values) / (n - 1) / n)


def simulate(seed: int = SIM_SEED, fast: bool = False) -> dict[str, object]:
    import random

    from ..sim.generate import generate_world, learner_count

    params = Params()
    seeds = tuple(range(seed, seed + (FAST_WORLDS if fast else len(SEEDS))))
    scores: dict[tuple[int, str], list[float]] = {(b, m): [] for b in BUDGETS for m in METHODS}
    untouched: list[float] = []

    for world_seed in seeds:
        world = generate_world(world_seed, learner_count(fast))
        ids = [c.concept_id for c in world.concepts]
        degree = {c: 0 for c in ids}
        for e in world.edges:
            degree[e.from_id] += 1
            degree[e.to_id] += 1
        top = max(degree.values()) or 1
        importance = {c: MIN_IMPORTANCE + (1.0 - MIN_IMPORTANCE) * degree[c] / top for c in ids}
        text_cov = coverage_matrix(ids, world.edges, params)
        true_edges = [
            Edge(a, b, "PREREQUISITE_OF", 1.0) for a, b in sorted(world.truth.true_prerequisites)
        ]
        true_cov = coverage_matrix(ids, true_edges, params)  # hidden: only real prerequisites
        end = world.events[-1].at

        for index, learner in enumerate(world.learners):
            lid = learner.learner_id
            rng = random.Random(world_seed * 1000 + index)  # noqa: S311  (seeded fake data)
            last: dict[str, float] = {}
            for ev in world.events:
                if ev.learner_id == lid and ev.kind in ("answer", "recall") and ev.concept_id:
                    last[ev.concept_id] = (end - ev.at).total_seconds() / 86400.0
            horizon = (end - world.start).total_seconds() / 86400.0
            hidden = {
                c: world.truth.skill[lid][c]
                * math.exp(-world.truth.forgetting_speed[lid] * last.get(c, horizon))
                for c in ids
            }
            believed = {
                c: min(1.0, max(0.0, hidden[c] + rng.gauss(0.0, RECALL_NOISE_SD))) for c in ids
            }
            concepts = [
                RevisionConcept(
                    c,
                    importance[c],
                    believed[c],
                    params.minutes_per_concept * (MINUTES_BASE + (1.0 - believed[c])),
                )
                for c in ids
            ]
            # the exam favours central concepts: weighted sample without replacement
            keyed = sorted(ids, key=lambda c: -(rng.random() ** (1.0 / importance[c])))
            exam = keyed[:EXAM_SIZE]
            untouched.append(sum(hidden[c] for c in exam))

            for budget in BUDGETS:
                chosen = {
                    "graph greedy": select(concepts, world.edges, budget, params, text_cov),
                    "random": random_pick(
                        concepts, world.edges, budget, params, world_seed * 7919 + index, text_cov
                    ),
                    "highest importance": highest_importance(
                        concepts, world.edges, budget, params, text_cov
                    ),
                    "lowest recall": lowest_mastery(
                        concepts, world.edges, budget, params, text_cov
                    ),
                }
                for method, sel in chosen.items():
                    scores[(budget, method)].append(_exam_score(sel, exam, hidden, true_cov))

    trials = len(untouched)
    shape = f"{len(seeds)} worlds x {len(world.learners)} learners = {trials} trials"
    print(f"I-31 revision budget (fake data, {shape})")
    print(
        f"  mean exam score of {EXAM_SIZE} concepts (higher is better; no revision = "
        f"{sum(untouched) / trials:.2f})"
    )
    print(f"  {'minutes':>7} " + " ".join(f"{m:>20}" for m in METHODS))
    out: dict[str, object] = {}
    for budget in BUDGETS:
        cells = []
        row: dict[str, float] = {}
        for m in METHODS:
            values = scores[(budget, m)]
            mean = sum(values) / len(values)
            cells.append(f"{mean:>11.2f} +/-{_standard_error(values):.2f}")
            row[m] = round(mean, 2)
        print(f"  {budget:>7} " + " ".join(f"{c:>20}" for c in cells))
        out[f"{budget}_min"] = row
    return out
