"""Seeded fake data for the Learner Lab: one fake subject, 20 fake learners, 60 days of events.

Everything is drawn from `random.Random(seed)`, so the same seed always gives the same world. The
world also carries the hidden truth (true skill per learner and concept, forgetting speed, habit
hours, which links are real prerequisites, planted knowledge gaps) so simulations can score
themselves against it.

ASSUMPTIONS (this is invented data, not evidence about real learners):
- A learner's skill on a concept is lowered when the skill on its prerequisites is low.
- Correctness is drawn from skill, decays with days since the concept was last practised, and gets a
  small boost when a hint is used.
- Study times cluster around one habit hour per learner; some learners skip many days.
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from ..core.contracts import Edge, Event

TOPIC_NAMES = ("Foundations", "Structures", "Processes", "Methods", "Applications")
CONCEPTS_PER_TOPIC = 8
LEARNER_COUNT = 20
FAST_LEARNERS = 8  # learners in a --fast run
DAYS = 60
START = datetime(2026, 1, 1, tzinfo=UTC)  # fixed: the generator never reads the clock

TZ_OFFSETS_MINUTES = (330, 0, 60, -300, 480)
HABIT_HOURS = (7, 12, 18, 20, 21, 22)
GUESS_RATE = 0.2  # chance of a correct answer with no knowledge
SLIP_RATE = 0.05  # chance of a wrong answer despite full knowledge
HINT_BOOST = 0.15  # added chance of a correct answer when a hint was used
UNPRACTISED_GAP_DAYS = 2.0  # assumed gap the first time a concept is practised
PLANTED_GAP_SKILL = 0.08  # true skill on a planted root-cause concept
PLANTED_SHARE = 0.4  # share of learners given one planted gap
LOW_PREREQ_SKILL = 0.5  # prerequisite skill below this starts to drag a concept down


# ── ASSUMPTIONS about how learners respond to help (invented, NOT evidence) ───────────────
# Used only by try_first.simulate(). Levels are 0..4 = ask to try, nudge, hint, worked step, full
# answer. They exist so the hint policy can be run end to end; they say nothing about real learners.
# Assumption: a learner who tries first and then gets help learns more than one who is handed the
# answer, and help makes the next attempt more likely to succeed.
GAIN_AFTER_TRYING = (0.40, 0.40, 0.35, 0.28, 0.22)  # learning gain by help level, tried first
GAIN_WITHOUT_TRYING = (0.12, 0.12, 0.10, 0.08, 0.05)  # learning gain by help level, did not try
SUCCESS_BOOST_PER_LEVEL = 0.12  # extra chance of getting it right per help level
MAX_SUCCESS = 0.95  # best chance of a correct attempt
GAVE_UP_PROBABILITY = 0.6  # chance a stuck learner with no help at all abandons the question
GAIN_AFTER_GIVING_UP_THEN_ASKING = 0.22  # gain for a stuck learner who finally asks for the answer
SECONDS_PER_ATTEMPT = 20.0  # time a failed attempt takes


def attempt_success_probability(skill: float, help_level: int) -> float:
    """Assumed chance of a correct attempt for a learner of true `skill` at a help level."""
    base = GUESS_RATE + (1.0 - GUESS_RATE - SLIP_RATE) * skill
    return min(MAX_SUCCESS, base + SUCCESS_BOOST_PER_LEVEL * help_level)


@dataclass(frozen=True)
class SimConcept:
    concept_id: str
    name: str
    topic: str


@dataclass(frozen=True)
class SimLearner:
    learner_id: str
    tz_offset_minutes: int  # minutes east of UTC: local time = UTC + offset
    skip_probability: float  # chance of skipping any given day


@dataclass(frozen=True)
class HiddenTruth:
    skill: dict[str, dict[str, float]]  # learner -> concept -> true skill, 0 to 1
    forgetting_speed: dict[str, float]  # learner -> exp decay rate per day
    peak_hour_local: dict[str, int]  # learner -> habit hour (local, 0 to 23)
    hint_propensity: dict[str, float]  # learner -> chance scale of asking for a hint
    true_prerequisites: frozenset[tuple[str, str]]  # (prerequisite, concept) pairs that are real
    planted_gap: dict[str, str]  # learner -> concept they truly do not know


@dataclass(frozen=True)
class World:
    seed: int
    start: datetime
    days: int
    concepts: tuple[SimConcept, ...]
    edges: tuple[Edge, ...]
    learners: tuple[SimLearner, ...]
    events: tuple[Event, ...]
    truth: HiddenTruth


def _clamp(value: float, low: float = 0.0, high: float = 1.0) -> float:
    return max(low, min(high, value))


def _build_graph(
    rng: random.Random,
) -> tuple[tuple[SimConcept, ...], tuple[Edge, ...], dict[str, list[str]]]:
    concepts: list[SimConcept] = []
    for t, topic in enumerate(TOPIC_NAMES):
        for k in range(CONCEPTS_PER_TOPIC):
            n = t * CONCEPTS_PER_TOPIC + k
            concepts.append(SimConcept(f"c{n + 1:02d}", f"{topic} {k + 1}", topic))

    prereqs: dict[str, list[str]] = {c.concept_id: [] for c in concepts}
    for t in range(len(TOPIC_NAMES)):
        base = t * CONCEPTS_PER_TOPIC
        for k in range(CONCEPTS_PER_TOPIC):
            cid = concepts[base + k].concept_id
            if k == 0:
                if t > 0:  # a topic starts from something in the previous topic
                    pick = rng.randrange(CONCEPTS_PER_TOPIC)
                    prereqs[cid].append(concepts[(t - 1) * CONCEPTS_PER_TOPIC + pick].concept_id)
                continue
            first = k - 1 if rng.random() < 0.7 else rng.randrange(k)
            prereqs[cid].append(concepts[base + first].concept_id)
            if k >= 2 and rng.random() < 0.35:
                other = rng.randrange(k)
                other_id = concepts[base + other].concept_id
                if other_id not in prereqs[cid]:
                    prereqs[cid].append(other_id)

    edges: list[Edge] = []
    for c in concepts:
        for p in prereqs[c.concept_id]:
            confidence = round(rng.uniform(0.6, 0.95), 3)
            if rng.random() < 0.2:  # the same fact, written the other way round
                edges.append(Edge(c.concept_id, p, "DEPENDS_ON", confidence))
            else:
                edges.append(Edge(p, c.concept_id, "PREREQUISITE_OF", confidence))
    for _ in range(5):  # a few links that are not prerequisites
        a, b = rng.sample(range(len(concepts)), 2)
        edges.append(
            Edge(
                concepts[a].concept_id,
                concepts[b].concept_id,
                "RELATED_TO",
                round(rng.uniform(0.4, 0.8), 3),
            )
        )
    return tuple(concepts), tuple(edges), prereqs


def _build_learners(
    rng: random.Random, count: int = LEARNER_COUNT
) -> tuple[
    tuple[SimLearner, ...], dict[str, float], dict[str, int], dict[str, float], dict[str, float]
]:
    learners: list[SimLearner] = []
    forgetting: dict[str, float] = {}
    peak: dict[str, int] = {}
    hint_propensity: dict[str, float] = {}
    ability: dict[str, float] = {}
    for i in range(count):
        lid = f"L{i + 1:02d}"
        skipper = rng.random() < 0.3
        learners.append(
            SimLearner(
                lid,
                rng.choice(TZ_OFFSETS_MINUTES),
                round(rng.uniform(0.35, 0.7) if skipper else rng.uniform(0.05, 0.2), 3),
            )
        )
        forgetting[lid] = round(rng.uniform(0.02, 0.15), 4)
        peak[lid] = rng.choice(HABIT_HOURS)
        hint_propensity[lid] = round(rng.uniform(0.05, 0.35), 3)
        ability[lid] = rng.uniform(0.35, 0.95)
    return tuple(learners), forgetting, peak, hint_propensity, ability


def _true_skill(
    rng: random.Random,
    concepts: tuple[SimConcept, ...],
    prereqs: dict[str, list[str]],
    ability: float,
    planted: str | None,
) -> dict[str, float]:
    skill: dict[str, float] = {}
    for c in concepts:  # prerequisites always come earlier in the list
        cid = c.concept_id
        if cid == planted:
            skill[cid] = PLANTED_GAP_SKILL
            continue
        value = _clamp(ability + rng.gauss(0.0, 0.12))
        if prereqs[cid]:
            gate = sum(min(1.0, skill[p] / LOW_PREREQ_SKILL) for p in prereqs[cid]) / len(
                prereqs[cid]
            )
            value *= 0.4 + 0.6 * gate
        skill[cid] = round(_clamp(value), 4)
    return skill


def _session_events(
    rng: random.Random,
    learner: SimLearner,
    day: int,
    available: int,
    concepts: tuple[SimConcept, ...],
    skill: dict[str, float],
    forgetting: float,
    peak_hour: int,
    hint_propensity: float,
    last_practised: dict[str, datetime],
) -> list[Event]:
    hour = int(round(rng.gauss(peak_hour, 1.2))) % 24
    local = START + timedelta(days=day, hours=hour, minutes=rng.randrange(60))
    at = local - timedelta(minutes=learner.tz_offset_minutes)
    lid = learner.learner_id
    median_ms = 4000 + 1000 * (hash_free_index(lid) % 10)
    events: list[Event] = [Event(lid, None, "session_start", at, source="quiz")]
    if rng.random() < 0.3:
        events.append(Event(lid, None, "revision_open", at, source="revision_studio"))

    for _ in range(rng.randint(4, 14)):
        cid = concepts[rng.randrange(available)].concept_id
        difficulty = round(rng.random(), 3)
        gap_days = (
            (at - last_practised[cid]).total_seconds() / 86400.0
            if cid in last_practised
            else UNPRACTISED_GAP_DAYS
        )
        hinted = rng.random() < hint_propensity * (0.5 + difficulty)
        p_correct = GUESS_RATE + (1.0 - GUESS_RATE - SLIP_RATE) * skill[cid] * math.exp(
            -forgetting * gap_days
        )
        if hinted:
            p_correct = min(1.0 - SLIP_RATE, p_correct + HINT_BOOST)
        correct = rng.random() < p_correct
        latency = int(
            median_ms
            * (0.6 + difficulty)
            * (1.3 if not correct else 1.0)
            * rng.lognormvariate(0, 0.3)
        )
        roll = rng.random()
        if roll < 0.03:
            events.append(Event(lid, cid, "doubt", at, source="doubt_popup", difficulty=difficulty))
            continue
        if hinted:
            events.append(
                Event(lid, cid, "hint_request", at, source="tutor", difficulty=difficulty)
            )
        if roll < 0.2:
            kind, source = "recall", "revision_studio"
        else:
            kind, source = "answer", ("flashcard" if roll < 0.5 else "quiz")
        events.append(
            Event(
                lid,
                cid,
                kind,
                at,
                correct=correct,
                latency_ms=latency,
                difficulty=difficulty,
                hints_used=1 if hinted else 0,
                source=source,
            )
        )
        last_practised[cid] = at
        at = at + timedelta(milliseconds=latency + 3000)

    if rng.random() > 0.05:  # a few sessions end without a recorded end
        events.append(Event(lid, None, "session_end", at, source="quiz"))
    return events


def hash_free_index(learner_id: str) -> int:
    """A stable number from a learner id (Python's built-in hash() changes between runs)."""
    return sum(ord(ch) * (i + 1) for i, ch in enumerate(learner_id))


def learner_count(fast: bool) -> int:
    """How many fake learners a normal or --fast run uses."""
    return FAST_LEARNERS if fast else LEARNER_COUNT


def generate_world(seed: int, learner_total: int = LEARNER_COUNT) -> World:
    """Build the whole fake world for `seed`. Deterministic. The default learner count gives
    exactly the world the earlier steps were measured on."""
    rng = random.Random(seed)  # noqa: S311  (seeded fake data, not security)
    concepts, edges, prereqs = _build_graph(rng)
    learners, forgetting, peak, hint_propensity, ability = _build_learners(rng, learner_total)

    skill: dict[str, dict[str, float]] = {}
    planted_gap: dict[str, str] = {}
    for learner in learners:
        lid = learner.learner_id
        planted: str | None = None
        if rng.random() < PLANTED_SHARE:
            # a root cause with something built on top of it
            roots = [
                c.concept_id
                for c in concepts
                if any(c.concept_id in prereqs[d.concept_id] for d in concepts)
            ]
            planted = rng.choice(roots)
            planted_gap[lid] = planted
        skill[lid] = _true_skill(rng, concepts, prereqs, ability[lid], planted)

    events: list[Event] = []
    for learner in learners:
        lid = learner.learner_id
        last_practised: dict[str, datetime] = {}
        for day in range(DAYS):
            if rng.random() < learner.skip_probability:
                continue
            available = min(len(concepts), 8 + int(day * 0.55))
            events.extend(
                _session_events(
                    rng,
                    learner,
                    day,
                    available,
                    concepts,
                    skill[lid],
                    forgetting[lid],
                    peak[lid],
                    hint_propensity[lid],
                    last_practised,
                )
            )
    events.sort(key=lambda e: (e.at, e.learner_id))

    truth = HiddenTruth(
        skill=skill,
        forgetting_speed=forgetting,
        peak_hour_local=peak,
        hint_propensity=hint_propensity,
        true_prerequisites=frozenset((p, cid) for cid, ps in prereqs.items() for p in ps),
        planted_gap=planted_gap,
    )
    return World(
        seed=seed,
        start=START,
        days=DAYS,
        concepts=concepts,
        edges=edges,
        learners=learners,
        events=tuple(events),
        truth=truth,
    )


def sample_skills(world: World, rng: random.Random) -> dict[str, float]:
    """True skill per concept for one more fake learner, from the world's real prerequisite
    structure. Uses the caller's rng, so it never changes `generate_world`'s output."""
    prereqs: dict[str, list[str]] = {c.concept_id: [] for c in world.concepts}
    for pre, con in sorted(world.truth.true_prerequisites):
        prereqs[con].append(pre)
    return _true_skill(rng, world.concepts, prereqs, rng.uniform(0.35, 0.95), None)
