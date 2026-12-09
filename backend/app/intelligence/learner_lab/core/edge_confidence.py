"""I-40: dual-evidence edge confidence. Pure.

A knowledge-graph link such as "A is needed for B" starts with a confidence from the text (the
language model and the quote check). Real learner behaviour then confirms or weakens it: if learners
who know A tend to do better on B than learners who do not, the link is more trustworthy. Each link
therefore carries two pieces of evidence: the source quote and what learners actually did.

learner_evidence: among learners with at least `min_answers_per_learner` answers on B, compare B
success for learners with high A (mastery >= `high_a_threshold`) and low A (<= `low_a_threshold`).
The effect is the difference of the two means with a standard error computed by hand
(sqrt(var_high / n_high + var_low / n_low)). The direction is:
  - "uninformative" with fewer than `min_learners` qualifying learners or fewer than
    `min_group_learners` in either group;
  - "supports" when effect >= `evidence_z` standard errors above zero;
  - "contradicts" when the effect's upper bound (effect + z * se) is below `min_meaningful_effect`,
    i.e. learners with high A do not do meaningfully better;
  - "uninformative" otherwise.

combine works in log-odds: logit(final) = logit(text) + shift, where
shift = learner_weight * shrunk_effect and shrunk_effect is shrunk towards zero by
n / (n + shrink_strength). For "supports" the effect is the gap itself; for "contradicts" it is the
gap minus `expected_effect` (negative). Learner evidence never moves an edge without being
informative, the upward move is capped at `max_boost`, and a confident text edge (text >=
`confident_text`) never falls below `floor` on learner evidence alone. Nothing is ever deleted: weak
links go to a human review list.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass

from .contracts import Edge, Params

PROB_EPS = 1e-6  # keeps logit finite at 0 and 1
NEUTRAL = 0.5


@dataclass(frozen=True)
class LearnerOutcome:
    learner_id: str
    a_mastery: float  # how well the learner knows the edge's from-concept (A)
    b_correct_rate: float  # share correct on the to-concept (B)
    n_b_answers: int


@dataclass(frozen=True)
class EdgeEvidence:
    effect: float  # mean B success of high-A learners minus low-A learners
    std_error: float
    n_learners: int  # learners with enough answers
    n_high: int
    n_low: int
    direction: str  # "supports", "contradicts" or "uninformative"


@dataclass(frozen=True)
class EdgeConfidence:
    text: float
    learner: float  # confidence from learner behaviour alone (0.5 means no information)
    final: float
    n_learners: int
    label: str  # "text only", "confirmed by learners" or "disputed by learners"
    explanation: str


@dataclass(frozen=True)
class ReviewItem:
    edge: Edge
    confidence: EdgeConfidence
    reason: str


def _logit(p: float) -> float:
    p = min(1.0 - PROB_EPS, max(PROB_EPS, p))
    return math.log(p / (1.0 - p))


def _sigmoid(x: float) -> float:
    return 1.0 / (1.0 + math.exp(-x))


def _mean_var(values: Sequence[float]) -> tuple[float, float]:
    mean = sum(values) / len(values)
    var = sum((v - mean) ** 2 for v in values) / (len(values) - 1)
    return mean, var


def learner_evidence(
    edge: Edge, outcomes: Sequence[LearnerOutcome], params: Params
) -> EdgeEvidence:
    """What learners' behaviour says about edge A -> B (A is `edge.from_id`)."""
    qualified = [o for o in outcomes if o.n_b_answers >= params.min_answers_per_learner]
    high = [o.b_correct_rate for o in qualified if o.a_mastery >= params.high_a_threshold]
    low = [o.b_correct_rate for o in qualified if o.a_mastery <= params.low_a_threshold]
    n = len(qualified)
    if (
        n < params.min_learners
        or len(high) < params.min_group_learners
        or len(low) < params.min_group_learners
    ):
        return EdgeEvidence(0.0, 0.0, n, len(high), len(low), "uninformative")
    mean_h, var_h = _mean_var(high)
    mean_l, var_l = _mean_var(low)
    effect = mean_h - mean_l
    se = math.sqrt(var_h / len(high) + var_l / len(low))
    if se > 0 and effect / se >= params.evidence_z:
        direction = "supports"
    elif effect + params.evidence_z * se < params.min_meaningful_effect:
        direction = "contradicts"
    else:
        direction = "uninformative"
    return EdgeEvidence(effect, se, n, len(high), len(low), direction)


def combine(text_confidence: float, evidence: EdgeEvidence, params: Params) -> EdgeConfidence:
    n = evidence.n_learners
    if evidence.direction == "supports":
        raw = evidence.effect
    elif evidence.direction == "contradicts":
        raw = evidence.effect - params.expected_effect
    else:
        return EdgeConfidence(
            text_confidence,
            NEUTRAL,
            text_confidence,
            n,
            "text only",
            f"Text confidence {text_confidence:.2f}; learner data is not conclusive "
            f"({n} learner{'s' if n != 1 else ''}).",
        )
    shift = params.learner_weight * raw * n / (n + params.shrink_strength)
    learner = _sigmoid(shift)
    shift = min(shift, params.max_boost)
    final = _sigmoid(_logit(text_confidence) + shift)
    if text_confidence >= params.confident_text:
        final = max(final, params.floor)
    if evidence.direction == "supports":
        label = "confirmed by learners"
        why = (
            f"learners who know it do {evidence.effect:.0%} better on the next concept "
            f"(+/- {evidence.std_error:.0%})"
        )
    else:
        label = "disputed by learners"
        why = (
            f"learners who know it do not do meaningfully better on the next concept "
            f"({evidence.effect:+.0%} +/- {evidence.std_error:.0%})"
        )
    return EdgeConfidence(
        text_confidence,
        learner,
        final,
        n,
        label,
        f"Text confidence {text_confidence:.2f} -> {final:.2f}: {why}, {n} learners.",
    )


def flag_review_queue(
    edges_with_confidence: Sequence[tuple[Edge, EdgeConfidence]], params: Params
) -> list[ReviewItem]:
    """Links a human should look at. Never deletes or hides anything."""
    queue: list[ReviewItem] = []
    for edge, conf in edges_with_confidence:
        if conf.text >= params.confident_text and conf.label == "disputed by learners":
            queue.append(ReviewItem(edge, conf, "text is confident but learners disagree"))
        elif (
            conf.text < params.low_text_confidence
            and conf.label == "confirmed by learners"
            and conf.learner >= params.review_threshold
        ):
            queue.append(ReviewItem(edge, conf, "text is unsure but learners strongly agree"))
    queue.sort(key=lambda r: (r.edge.from_id, r.edge.to_id, r.edge.relation))
    return queue


# ── simulation ───────────────────────────────────────────────────────────────

SIM_SEED = 1
LEARNER_COUNTS = (10, 30, 100)
REPEATS = 5  # fresh sets of learners per size, averaged
FAST_REPEATS = 2  # the same in a --fast run
ANSWERS_PER_LEARNER = 10  # answers each learner gave on each concept
A_NOISE_SD = 0.1  # error in the observed mastery on A
FALSE_TEXT_RANGE = (0.5, 0.9)  # text confidence of planted wrong links ("plausible")
TRUE_TEXT_RANGE = (0.6, 0.95)  # the fake world's text confidence for real links
THRESHOLD = 0.7  # a link counts as "real" when its confidence is at least this
METHODS = ("text only", "text + learners")


def _auc(scores: Sequence[float], labels: Sequence[bool]) -> float:
    """Chance a random real link outscores a random wrong one (ties count half)."""
    pos = [s for s, y in zip(scores, labels, strict=True) if y]
    neg = [s for s, y in zip(scores, labels, strict=True) if not y]
    wins = sum(1.0 if p > q else 0.5 if p == q else 0.0 for p in pos for q in neg)
    return wins / (len(pos) * len(neg))


def simulate(seed: int = SIM_SEED, fast: bool = False) -> dict[str, object]:
    import random

    from ..sim.generate import (
        GUESS_RATE,
        SLIP_RATE,
        generate_world,
        learner_count,
        sample_skills,
    )

    params = Params()
    repeats = FAST_REPEATS if fast else REPEATS
    world = generate_world(seed, learner_count(fast))
    rng = random.Random(seed)  # noqa: S311  (seeded fake data, not security)

    true_pairs: dict[tuple[str, str], float] = {}
    for e in world.edges:
        if e.relation == "PREREQUISITE_OF":
            pair = (e.from_id, e.to_id)
        elif e.relation == "DEPENDS_ON":
            pair = (e.to_id, e.from_id)
        else:
            continue
        true_pairs[pair] = max(true_pairs.get(pair, 0.0), e.text_confidence)

    ancestors: dict[str, set[str]] = {c.concept_id: set() for c in world.concepts}
    for _ in world.concepts:  # close the prerequisite relation
        for pre, con in world.truth.true_prerequisites:
            ancestors[con] |= {pre} | ancestors[pre]
    ids = [c.concept_id for c in world.concepts]
    wrong_pairs: dict[tuple[str, str], float] = {}
    while len(wrong_pairs) < len(true_pairs):
        a, b = rng.sample(ids, 2)
        if (a, b) in true_pairs or a in ancestors[b] or b in ancestors[a]:
            continue
        wrong_pairs[(a, b)] = round(rng.uniform(*FALSE_TEXT_RANGE), 3)

    links = [(Edge(a, b, "PREREQUISITE_OF", c), True) for (a, b), c in sorted(true_pairs.items())]
    links += [
        (Edge(a, b, "PREREQUISITE_OF", c), False) for (a, b), c in sorted(wrong_pairs.items())
    ]
    labels = [real for _, real in links]
    wrong_total = labels.count(False)

    print(
        f"I-40 edge confidence (fake data, seed {seed}, {len(true_pairs)} real and "
        f"{wrong_total} planted wrong links, mean of {repeats} runs)"
    )
    print(
        f"  {'learners':>8} {'method':<16} {'precision':>9} {'recall':>7} {'AUC':>6} "
        f"{'wrong caught':>13} {'real flagged':>13}"
    )
    out: dict[str, object] = {}
    for n_learners in LEARNER_COUNTS:
        totals: dict[str, list[float]] = {m: [0.0, 0.0, 0.0] for m in METHODS}
        caught = flagged_real = 0.0
        for _ in range(repeats):
            skills = [sample_skills(world, rng) for _ in range(n_learners)]
            scored: list[tuple[Edge, EdgeConfidence]] = []
            for edge, _real in links:
                outcomes = []
                for index, sk in enumerate(skills):
                    seen_a = min(1.0, max(0.0, sk[edge.from_id] + rng.gauss(0.0, A_NOISE_SD)))
                    p = GUESS_RATE + (1.0 - GUESS_RATE - SLIP_RATE) * sk[edge.to_id]
                    hits = sum(rng.random() < p for _ in range(ANSWERS_PER_LEARNER))
                    outcomes.append(
                        LearnerOutcome(
                            f"s{index}", seen_a, hits / ANSWERS_PER_LEARNER, ANSWERS_PER_LEARNER
                        )
                    )
                evidence = learner_evidence(edge, outcomes, params)
                scored.append((edge, combine(edge.text_confidence, evidence, params)))
            for method in METHODS:
                scores = [c.text if method == "text only" else c.final for _, c in scored]
                predicted = [s >= THRESHOLD for s in scores]
                tp = sum(1 for p_, y in zip(predicted, labels, strict=True) if p_ and y)
                precision = tp / max(1, sum(predicted))
                recall = tp / labels.count(True)
                totals[method][0] += precision / repeats
                totals[method][1] += recall / repeats
                totals[method][2] += _auc(scores, labels) / repeats
            queue = flag_review_queue(scored, params)
            wrong_set = {(e.from_id, e.to_id) for (e, real) in links if not real}
            caught += sum(1 for r in queue if (r.edge.from_id, r.edge.to_id) in wrong_set) / repeats
            flagged_real += (
                sum(1 for r in queue if (r.edge.from_id, r.edge.to_id) not in wrong_set) / repeats
            )
        for method in METHODS:
            precision, recall, auc = totals[method]
            extra = (
                f"{caught:>9.1f}/{wrong_total:<3} {flagged_real:>13.1f}"
                if method == METHODS[1]
                else f"{'-':>13} {'-':>13}"
            )
            row = f"{n_learners:>8} {method:<16} {precision:>9.2f} {recall:>7.2f} {auc:>6.2f}"
            print(f"  {row} {extra}")
            out[f"{n_learners}_{method}"] = {
                "precision": round(precision, 2),
                "recall": round(recall, 2),
                "auc": round(auc, 2),
            }
        out[f"{n_learners}_review_queue"] = {
            "wrong_caught": round(caught, 1),
            "real_flagged": round(flagged_real, 1),
        }
    print("  Note: simulated data only. It says nothing yet about real learners.")
    return out
