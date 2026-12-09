"""I-03: root-cause diagnosis. When a learner struggles with concept C, which prerequisite is the
most likely reason? Pure; takes a dict of ConceptState and the edges, nothing else.

suspicion(P) = (1 - mastery(P)) * edge_chain_confidence(P -> C) * recency_factor(P)

- Prerequisite links are PREREQUISITE_OF (from is the prerequisite) and DEPENDS_ON, IS_A, PART_OF
  (to is the prerequisite), the same direction rules as the rb-2 module. Links below
  `prereq_edge_floor` and links to unknown concepts are ignored.
- edge_chain_confidence: the product of text_confidence along the strongest prerequisite path from
  P to C (at most `max_hops` hops), times `hop_decay ** (hops - 1)` for every extra hop. Strongest
  means highest; ties go to the shorter path, then to the lexicographically smaller path.
- recency_factor: 1.0 when P was practised within `fresh_days`. Beyond that it grows smoothly
  towards `1 + recency_boost` (half way after `recency_halflife_days`): a weak prerequisite left
  alone for a long time is more likely to be the cause than one just practised. A concept never
  practised gets `unseen_suspicion`. (The prompt's wording "1.0 when fresh, decays, more
  suspicious with time" pulls two ways; this is one reading of it, flagged in the report.)
- Prerequisites whose mastery is above `fine_mastery` are not suspects. A concept missing from
  `states` counts as unseen at the prior mastery.
- The result is the top_k by suspicion, ties by shorter path then concept id. No LLM.
"""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime

from .contracts import ConceptState, Edge, Params

SECONDS_PER_DAY = 86400.0
FORWARD_RELATIONS = frozenset({"PREREQUISITE_OF"})
BACKWARD_RELATIONS = frozenset({"DEPENDS_ON", "IS_A", "PART_OF"})


@dataclass(frozen=True)
class Suspect:
    concept_id: str
    suspicion: float
    path: tuple[str, ...]  # from the suspect to the struggling concept
    reason: str


def _adjacency(edges: Sequence[Edge], params: Params) -> dict[str, list[tuple[str, float]]]:
    """concept -> [(its prerequisite, text confidence)], best confidence per pair."""
    best: dict[tuple[str, str], float] = {}
    for e in edges:
        if e.relation in FORWARD_RELATIONS:
            pre, con = e.from_id, e.to_id
        elif e.relation in BACKWARD_RELATIONS:
            pre, con = e.to_id, e.from_id
        else:
            continue
        if pre == con or e.text_confidence < params.prereq_edge_floor:
            continue
        best[(pre, con)] = max(best.get((pre, con), 0.0), e.text_confidence)
    adjacency: dict[str, list[tuple[str, float]]] = {}
    for (pre, con), confidence in sorted(best.items()):
        adjacency.setdefault(con, []).append((pre, confidence))
    return adjacency


def _better(new: tuple[float, tuple[str, ...]], held: tuple[float, tuple[str, ...]]) -> bool:
    """Higher confidence wins; then fewer hops; then the lexicographically smaller path."""
    if new[0] != held[0]:
        return new[0] > held[0]
    if len(new[1]) != len(held[1]):
        return len(new[1]) < len(held[1])
    return new[1] < held[1]


def prerequisite_paths(
    concept_id: str, edges: Sequence[Edge], params: Params
) -> dict[str, tuple[float, tuple[str, ...]]]:
    """Each prerequisite within `max_hops` with its best (chain confidence, path to the concept)."""
    adjacency = _adjacency(edges, params)
    best: dict[str, tuple[float, tuple[str, ...]]] = {}

    def walk(path: tuple[str, ...], product: float) -> None:
        if len(path) - 1 >= params.max_hops:
            return
        for pre, confidence in adjacency.get(path[0], []):
            if pre in path:
                continue
            new_path = (pre, *path)
            hops = len(new_path) - 1
            new_product = product * confidence
            chain = new_product * params.hop_decay ** (hops - 1)
            held = best.get(pre)
            if held is None or _better((chain, new_path), held):
                best[pre] = (chain, new_path)
            walk(new_path, new_product)

    walk((concept_id,), 1.0)
    return best


def _recency_factor(state: ConceptState | None, now: datetime, params: Params) -> float:
    if state is None or state.last_seen is None:
        return params.unseen_suspicion
    days = max(0.0, (now - state.last_seen).total_seconds() / SECONDS_PER_DAY)
    if days <= params.fresh_days:
        return 1.0
    over = days - params.fresh_days
    growth = 1.0 - math.pow(0.5, over / params.recency_halflife_days)
    return 1.0 + params.recency_boost * growth


def diagnose(
    concept_id: str,
    states: Mapping[str, ConceptState],
    edges: Sequence[Edge],
    now: datetime,
    params: Params,
    top_k: int = 3,
) -> list[Suspect]:
    suspects: list[Suspect] = []
    for pre, (chain, path) in prerequisite_paths(concept_id, edges, params).items():
        state = states.get(pre)
        mastery = state.mastery if state is not None else params.prior_mastery
        if state is not None and state.last_seen is not None and mastery > params.fine_mastery:
            continue
        if state is None or state.last_seen is None:
            mastery = params.prior_mastery
        recency = _recency_factor(state, now, params)
        suspicion = (1.0 - mastery) * chain * recency
        hops = len(path) - 1
        if state is None or state.last_seen is None:
            practised = "never practised"
        else:
            days = max(0, math.floor((now - state.last_seen).total_seconds() / SECONDS_PER_DAY))
            practised = f"last practised {days} day{'s' if days != 1 else ''} ago"
        suspects.append(
            Suspect(
                pre,
                suspicion,
                path,
                f"mastery {mastery:.2f}, {practised}, link confidence {chain:.2f} over "
                f"{hops} hop{'s' if hops != 1 else ''}",
            )
        )
    suspects.sort(key=lambda s: (-s.suspicion, len(s.path), s.concept_id))
    return suspects[:top_k]


# ── simulation ───────────────────────────────────────────────────────────────

SIM_SEED = 1
TOP_K = 3


def _own_mastery(answers: int, correct: int, params: Params) -> float:
    strength = params.own_prior_strength
    return (correct + params.prior_mastery * strength) / (answers + strength)


def simulate(seed: int = SIM_SEED, fast: bool = False) -> dict[str, object]:
    from ..sim.generate import generate_world, learner_count

    params = Params()
    world = generate_world(seed, learner_count(fast))
    ids = [c.concept_id for c in world.concepts]
    hits: dict[str, list[float]] = {
        "diagnose": [0.0, 0.0],
        "lowest_mastery": [0.0, 0.0],
        "random": [0.0, 0.0],
    }
    cases = 0

    for learner in world.learners:
        lid = learner.learner_id
        root = world.truth.planted_gap.get(lid)
        if root is None:
            continue
        counts: dict[str, list[int]] = {c: [0, 0] for c in ids}
        seen: dict[str, datetime] = {}
        for e in world.events:
            if e.learner_id != lid or e.kind not in ("answer", "recall"):
                continue
            cid = e.concept_id
            if cid is None or e.correct is None:
                continue
            paths = prerequisite_paths(cid, world.edges, params)
            if not e.correct and root in paths:
                states = {
                    c: ConceptState(
                        c,
                        _own_mastery(counts[c][0], counts[c][1], params),
                        counts[c][0] / (counts[c][0] + params.own_prior_strength),
                        seen.get(c),
                        params.default_stability_days,
                    )
                    for c in ids
                }
                cases += 1
                ranked = [s.concept_id for s in diagnose(cid, states, world.edges, e.at, params)]
                lowest = sorted(paths, key=lambda p: (states[p].mastery, p))
                for k, slot in ((1, 0), (TOP_K, 1)):
                    hits["diagnose"][slot] += int(root in ranked[:k])
                    hits["lowest_mastery"][slot] += int(root in lowest[:k])
                    hits["random"][slot] += min(k, len(paths)) / len(paths)
            counts[cid][0] += 1
            counts[cid][1] += int(e.correct)
            seen[cid] = e.at

    print(f"I-03 diagnosis (fake data, seed {seed}, {cases} failed answers with a planted cause)")
    print(f"  {'method':<16} {'top-1':>7} {'top-3':>7}")
    top1_by: dict[str, float] = {}
    top3_by: dict[str, float] = {}
    out: dict[str, object] = {"cases": cases}
    for name, (top1, top3) in hits.items():
        r1, r3 = (top1 / cases, top3 / cases) if cases else (0.0, 0.0)
        print(f"  {name:<16} {r1:>7.1%} {r3:>7.1%}")
        out[name] = f"{r1:.1%} / {r3:.1%}"
        top1_by[name], top3_by[name] = round(r1, 4), round(r3, 4)
    out["top1"] = top1_by
    out["top3"] = top3_by
    return out
