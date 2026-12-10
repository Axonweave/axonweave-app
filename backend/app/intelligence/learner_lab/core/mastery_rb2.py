"""I-02: rb-2, prerequisite-aware mastery with forgetting. Pure.

rb-1 scores each concept from its own evidence only. rb-2 adds two things: prerequisites shift the
estimate of a thinly evidenced concept, and mastery fades with time since last practice.

Input: concept_id -> ConceptState (the rb-1 style own-evidence value), edges, now, params.
Output: concept_id -> ConceptState (rb-2 values) and concept_id -> explain (how each part
contributed).

Algorithm:
1. Prerequisite edges are PREREQUISITE_OF, DEPENDS_ON, IS_A and PART_OF. `A PREREQUISITE_OF B`
   makes A the prerequisite of B. `A DEPENDS_ON B`, `A IS_A B` and `A PART_OF B` make B the
   prerequisite of A (the general or enclosing idea comes first). Edges below
   `prereq_edge_floor`, self links and links to unknown concepts are ignored; duplicates keep
   the highest text confidence.
2. Concepts are processed in topological order, so a prerequisite is final before what depends
   on it. A cycle never crashes: the weakest edge inside it is dropped (ties by ids), repeating
   until there is no cycle. The dropped edge is counted in explain[concept]["cycle_edges_dropped"].
3. prereq_signal = mean of the prerequisites' rb-2 mastery, each weighted by
   edge text_confidence * that prerequisite's confidence (a prerequisite with no evidence says
   nothing). No weight means no signal and no lift.
4. lift = prereq_weight * (1 - own_confidence) * (prereq_signal - prior). The less own evidence a
   concept has, the more its prerequisites matter. The result is clamped to [0, 1].
5. An upward lift can never carry mastery above `lift_cap` unless the concept's own evidence was
   already higher, so prerequisites alone cannot make a concept look proficient.
6. forgetting: effective = prior + (lifted - prior) * exp(-days_since_last_seen / stability_days).
   A concept never seen stays at the prior with confidence 0.
7. explain[concept] has "own", "prereq_signal", "prereq_lift" (lifted minus own) and
   "forgetting_drop" (lifted minus effective, positive when mastery faded).
"""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from datetime import datetime

from .contracts import ConceptState, Edge, Params

SECONDS_PER_DAY = 86400.0
FORWARD_RELATIONS = frozenset({"PREREQUISITE_OF"})  # from_id is the prerequisite of to_id
BACKWARD_RELATIONS = frozenset({"DEPENDS_ON", "IS_A", "PART_OF"})  # to_id is the prerequisite


def _clamp(value: float) -> float:
    return max(0.0, min(1.0, value))


def prerequisite_pairs(
    edges: Sequence[Edge], known: set[str], params: Params
) -> dict[tuple[str, str], float]:
    """(prerequisite, concept) -> text confidence, for edges that count as prerequisites."""
    best: dict[tuple[str, str], float] = {}
    for e in edges:
        if e.relation in FORWARD_RELATIONS:
            pre, con = e.from_id, e.to_id
        elif e.relation in BACKWARD_RELATIONS:
            pre, con = e.to_id, e.from_id
        else:
            continue
        if pre == con or pre not in known or con not in known:
            continue
        if e.text_confidence < params.prereq_edge_floor:
            continue
        best[(pre, con)] = max(best.get((pre, con), 0.0), e.text_confidence)
    return best


def _kahn(nodes: Sequence[str], live: Mapping[tuple[str, str], float]) -> list[str]:
    indegree = dict.fromkeys(nodes, 0)
    out: dict[str, list[str]] = {n: [] for n in nodes}
    for a, b in sorted(live):
        out[a].append(b)
        indegree[b] += 1
    ready = sorted(n for n in nodes if indegree[n] == 0)
    order: list[str] = []
    while ready:
        node = ready.pop(0)
        order.append(node)
        for nxt in out[node]:
            indegree[nxt] -= 1
            if indegree[nxt] == 0:
                ready.append(nxt)
        ready.sort()
    return order


def topological_order(
    nodes: Sequence[str], pairs: Mapping[tuple[str, str], float]
) -> tuple[list[str], list[tuple[str, str]]]:
    """A prerequisites-first order and the edges dropped to break cycles. Never raises."""
    live = dict(pairs)
    dropped: list[tuple[str, str]] = []
    while True:
        order = _kahn(nodes, live)
        if len(order) == len(nodes):
            return order, dropped
        core = set(nodes) - set(order)
        changed = True
        while changed:  # keep only nodes that sit on or between cycles
            changed = False
            for n in sorted(core):
                has_out = any(a == n and b in core for (a, b) in live)
                has_in = any(b == n and a in core for (a, b) in live)
                if not (has_out and has_in):
                    core.discard(n)
                    changed = True
        inside = {k: v for k, v in live.items() if k[0] in core and k[1] in core}
        weakest = min(inside, key=lambda k: (inside[k], k))
        del live[weakest]
        dropped.append(weakest)


def rb2(
    states: Mapping[str, ConceptState],
    edges: Sequence[Edge],
    now: datetime,
    params: Params,
) -> tuple[dict[str, ConceptState], dict[str, dict[str, float]]]:
    prior = params.prior_mastery
    nodes = sorted(states)
    pairs = prerequisite_pairs(edges, set(nodes), params)
    order, dropped = topological_order(nodes, pairs)
    live = {k: v for k, v in pairs.items() if k not in set(dropped)}
    prereqs: dict[str, list[tuple[str, float]]] = {n: [] for n in nodes}
    for (pre, con), confidence in sorted(live.items()):
        prereqs[con].append((pre, confidence))
    cycle_drops: dict[str, int] = {n: 0 for n in nodes}
    for _, con in dropped:
        cycle_drops[con] += 1

    out: dict[str, ConceptState] = {}
    explain: dict[str, dict[str, float]] = {}
    for cid in order:
        own = states[cid]
        stability = own.stability_days if own.stability_days > 0 else params.default_stability_days
        if own.last_seen is None:  # never seen: stays at the prior with no confidence
            out[cid] = ConceptState(cid, prior, 0.0, None, stability)
            explain[cid] = {
                "own": prior,
                "prereq_signal": prior,
                "prereq_lift": 0.0,
                "forgetting_drop": 0.0,
                "cycle_edges_dropped": float(cycle_drops[cid]),
            }
            continue

        weight_total = signal_sum = 0.0
        for pre, edge_confidence in prereqs[cid]:
            weight = edge_confidence * out[pre].confidence
            weight_total += weight
            signal_sum += weight * out[pre].mastery
        signal = signal_sum / weight_total if weight_total > 0 else prior
        lift = params.prereq_weight * (1.0 - own.confidence) * (signal - prior)
        lifted = _clamp(own.mastery + lift)
        if lift > 0:
            lifted = min(lifted, max(own.mastery, params.lift_cap))

        days = max(0.0, (now - own.last_seen).total_seconds() / SECONDS_PER_DAY)
        effective = prior + (lifted - prior) * math.exp(-days / stability)
        out[cid] = ConceptState(cid, _clamp(effective), own.confidence, own.last_seen, stability)
        explain[cid] = {
            "own": own.mastery,
            "prereq_signal": signal,
            "prereq_lift": lifted - own.mastery,
            "forgetting_drop": lifted - effective,
            "cycle_edges_dropped": float(cycle_drops[cid]),
        }
    return {cid: out[cid] for cid in nodes}, {cid: explain[cid] for cid in nodes}


def own_state(
    concept_id: str, answers: int, correct: int, last_seen: datetime | None, params: Params
) -> ConceptState:
    """A simple own-evidence estimate standing in for rb-1: a smoothed correct rate, with
    confidence growing with the number of answers."""
    strength = params.own_prior_strength
    mastery = (correct + params.prior_mastery * strength) / (answers + strength)
    confidence = answers / (answers + strength)
    return ConceptState(concept_id, mastery, confidence, last_seen, params.default_stability_days)


# ── simulation ───────────────────────────────────────────────────────────────

SIM_SEED = 1
HOLDOUT_SHARE = 0.3  # share of each learner's answers hidden as "the future"
PROB_FLOOR = 1e-3  # predictions are kept inside [floor, 1 - floor] for log-loss


def _log_loss(pairs: Sequence[tuple[float, bool]]) -> float:
    total = 0.0
    for p, y in pairs:
        p = min(1.0 - PROB_FLOOR, max(PROB_FLOOR, p))
        total -= math.log(p if y else 1.0 - p)
    return total / len(pairs)


def _accuracy(pairs: Sequence[tuple[float, bool]], threshold: float) -> float:
    return sum(1 for p, y in pairs if (p >= threshold) == y) / len(pairs)


def simulate(seed: int = SIM_SEED, fast: bool = False) -> dict[str, object]:
    import random

    from ..sim.generate import generate_world, learner_count

    params = Params()
    world = generate_world(seed, learner_count(fast))
    rng = random.Random(seed)  # noqa: S311  (seeded fake data, not security)
    ids = [c.concept_id for c in world.concepts]
    own_preds: list[tuple[float, bool]] = []
    rb2_preds: list[tuple[float, bool]] = []
    base_preds: list[tuple[float, bool]] = []

    for learner in world.learners:
        attempts = [
            e
            for e in world.events
            if e.learner_id == learner.learner_id
            and e.kind in ("answer", "recall")
            and e.concept_id is not None
            and e.correct is not None
        ]
        counts: dict[str, list[int]] = {c: [0, 0] for c in ids}
        seen: dict[str, datetime] = {}
        for e in attempts:  # time order: the generator already sorted events
            cid = e.concept_id
            assert cid is not None and e.correct is not None
            if rng.random() < HOLDOUT_SHARE:  # hidden: predict it from what came before
                own = {
                    c: own_state(c, counts[c][0], counts[c][1], seen.get(c), params) for c in ids
                }
                lifted, _ = rb2(own, world.edges, e.at, params)
                own_preds.append((own[cid].mastery, e.correct))
                rb2_preds.append((lifted[cid].mastery, e.correct))
                base_preds.append((params.prior_mastery, e.correct))
            else:
                counts[cid][0] += 1
                counts[cid][1] += int(e.correct)
                seen[cid] = e.at

    results: dict[str, tuple[float, float]] = {
        "own_only": (_accuracy(own_preds, params.prior_mastery), _log_loss(own_preds)),
        "rb2": (_accuracy(rb2_preds, params.prior_mastery), _log_loss(rb2_preds)),
        "always_0.5": (_accuracy(base_preds, params.prior_mastery), _log_loss(base_preds)),
    }
    print(f"I-02 rb-2 mastery (fake data, seed {seed}, {len(own_preds)} hidden answers)")
    print(f"  {'method':<12} {'accuracy':>9} {'log-loss':>9}")
    for name, (accuracy, loss) in results.items():
        print(f"  {name:<12} {accuracy:>9.3f} {loss:>9.3f}")
    own_loss = results["own_only"][1]
    rb2_loss = results["rb2"][1]
    verdict = (
        "rb-2 beats own-evidence-only on log-loss"
        if rb2_loss < own_loss
        else "rb-2 does NOT beat own-evidence-only on log-loss"
    )
    print(f"  verdict: {verdict}")
    return {
        "hidden": len(own_preds),
        "own_loss": round(own_loss, 4),
        "rb2_loss": round(rb2_loss, 4),
    }
