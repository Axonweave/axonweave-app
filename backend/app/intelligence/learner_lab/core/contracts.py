"""Plain data shapes shared by every Learner Lab module.

Frozen dataclasses only; no behaviour, no imports from the rest of the app. `Params` holds every
tunable number the lab's algorithms use, so no algorithm contains a magic number. Later steps add
fields here as they need them.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

# The nine relationship types of the app's knowledge graph (copied, not imported, to stay isolated).
RELATION_TYPES: tuple[str, ...] = (
    "IS_A",
    "PART_OF",
    "PREREQUISITE_OF",
    "DEPENDS_ON",
    "RELATED_TO",
    "CONTRASTS_WITH",
    "USES",
    "APPLIED_IN",
    "EXAMPLE_OF",
)

EVENT_KINDS: tuple[str, ...] = (
    "answer",
    "recall",
    "doubt",
    "hint_request",
    "session_start",
    "session_end",
    "revision_open",
)

EVENT_SOURCES: tuple[str, ...] = (
    "quiz",
    "flashcard",
    "tutor",
    "revision_studio",
    "doubt_popup",
)


@dataclass(frozen=True)
class Event:
    """One thing a learner did. Never holds free text."""

    learner_id: str
    concept_id: str | None
    kind: str  # one of EVENT_KINDS
    at: datetime  # timezone aware
    correct: bool | None = None
    latency_ms: int | None = None
    difficulty: float | None = None  # 0 (easy) to 1 (hard)
    hints_used: int = 0
    source: str = "quiz"  # one of EVENT_SOURCES


@dataclass(frozen=True)
class Edge:
    """A directed link between two concepts, with the confidence the text gave it."""

    from_id: str
    to_id: str
    relation: str  # one of RELATION_TYPES
    text_confidence: float  # 0 to 1


@dataclass(frozen=True)
class ConceptState:
    """What is currently believed about one learner's grasp of one concept."""

    concept_id: str
    mastery: float  # 0 to 1
    confidence: float  # 0 to 1: how much evidence is behind `mastery`
    last_seen: datetime | None
    stability_days: float  # how slowly this learner forgets this concept


@dataclass(frozen=True)
class LearnerProfile:
    """How one learner tends to study, derived from their events."""

    learner_id: str
    active_hour_histogram: tuple[float, ...]  # 24 weights over local hours, summing to 1 (or all 0)
    median_latency_ms: float
    hint_rate: float  # hints used per answer
    forgetting_speed: float  # accuracy lost per day between attempts
    preferred_session_minutes: int


@dataclass(frozen=True)
class Params:
    """Every tunable number used by the lab's modules, with its default."""

    # shared
    prior_mastery: float = 0.5  # mastery assumed with no evidence (same prior as rb-1)
    default_stability_days: float = 7.0  # forgetting time scale when nothing is known

    # I-01 event profile
    hour_decay: float = 0.97  # weight per day of age for each event in the hour histogram
    latency_cap_ms: int = 120_000  # answers slower than this are treated as outliers
    profile_window_days: int = 30  # window for the hint rate
    default_forgetting_speed: float = 0.05  # accuracy lost per day when data is too thin
    min_forgetting_speed: float = 0.005  # clamp: slowest plausible forgetting
    max_forgetting_speed: float = 0.3  # clamp: fastest plausible forgetting
    min_gap_days_for_forgetting: float = 1.0  # attempts closer than this are not "spaced"
    min_session_minutes: int = 5  # clamp for preferred session length
    max_session_minutes: int = 90
    default_session_minutes: int = 20  # when no complete session is seen
    default_latency_ms: float = 8000.0  # median latency reported when there are no timed answers
    min_forgetting_concepts: int = (
        3  # concepts with spaced answers needed to trust a forgetting estimate
    )
    min_forgetting_pairs: int = 12  # spaced answer pairs needed for "ok" forgetting confidence
    forgetting_shrink_pairs: float = (
        200.0  # pairs of evidence worth as much as the group default (0 = no shrinking)
    )

    # I-02 mastery rb-2
    prereq_weight: float = 0.3  # how strongly prerequisites shift a thinly evidenced concept
    lift_cap: float = 0.7  # prerequisite signal alone never lifts mastery above this
    prereq_edge_floor: float = 0.0  # ignore prerequisite edges below this text confidence
    own_prior_strength: float = (
        2.0  # pseudo-answers the own-evidence estimate starts with (rb-1 stand-in)
    )

    # I-03 diagnosis
    hop_decay: float = 0.85  # confidence kept per extra hop on a prerequisite path
    max_hops: int = 3  # longest prerequisite path searched
    fresh_days: float = 3.0  # practiced this recently: no recency suspicion
    unseen_suspicion: float = 0.8  # recency factor for a never-practiced prerequisite
    fine_mastery: float = 0.75  # suspects with mastery above this are ignored
    recency_halflife_days: float = 14.0  # how fast suspicion grows after the fresh window
    recency_boost: float = 0.5  # most extra suspicion a long-unpractised prerequisite can gain

    # I-15 Elo ratings
    elo_scale: float = 400.0  # rating points per factor of ten in odds
    k_start: float = 40.0  # rating step for brand-new items and learners
    k_min: float = 8.0  # smallest rating step
    k_decay_answers: float = 30.0  # answers over which the step shrinks toward k_min
    hint_credit_penalty: float = 0.5  # share of credit lost for a correct answer with a hint
    initial_rating: float = 1000.0  # starting ability and difficulty
    max_rating_drift: float = 400.0  # ratings stay within this distance of the start
    target_success: float = 0.75  # desirable-difficulty success rate for the next item

    # I-21 try-first
    struggle_mastery: float = 0.35  # below this a learner is treated as struggling
    high_hint_rate: float = 0.3  # a hint rate above this counts as "high"
    max_hints_before_answer: int = 2  # hints used before the full answer is allowed
    stuck_seconds: float = 90.0  # seconds on a question before it counts as stuck

    # I-31 revision budget
    hop_coverage: float = 0.5  # coverage kept per hop when revising a neighbour
    minutes_per_concept: float = 6.0  # default revision time for one concept

    # I-33 nudges
    window_hours: int = 2  # length of the best study window
    min_profile_strength: float = 0.15  # share of activity the best window needs to count
    quiet_start_hour: int = 22  # no nudges from this local hour...
    quiet_end_hour: int = 7  # ...until this local hour
    max_per_day: int = 1  # hard daily cap on nudges
    max_per_week: int = 4  # hard weekly cap on nudges
    min_gap_hours: float = 20.0  # minimum time between nudges
    window_slack_minutes: int = 30  # how early before the window a nudge may go
    backoff_base: float = 2.0  # days of waiting grows by this factor per ignored nudge
    max_ignored_streak: int = 4  # stop nudging after this many ignored in a row

    # I-40 edge confidence
    learner_weight: float = 10.0  # log-odds added per unit of (shrunk) learner effect
    floor: float = 0.2  # learner evidence alone never pushes a confident text edge below this
    max_boost: float = 1.0  # most log-odds learner evidence can add
    min_learners: int = 10  # fewer learners than this means "uninformative"
    min_answers_per_learner: int = 3  # answers needed for a learner to count
    high_a_threshold: float = 0.7  # prerequisite mastery counted as "high"
    low_a_threshold: float = 0.4  # prerequisite mastery counted as "low"
    shrink_strength: float = 20.0  # sample size at which an effect is half trusted
    confident_text: float = 0.7  # text confidence counted as "high" for the review queue
    review_threshold: float = 0.8  # learner confidence above which a low-text edge is reviewed
    low_text_confidence: float = 0.4  # text confidence counted as "low" for the review queue
    min_group_learners: int = 2  # learners needed in each of the high and low groups
    evidence_z: float = 1.645  # standard errors needed to call an effect real (one-sided 95%)
    expected_effect: float = (
        0.15  # B-success gap expected between high and low A if the link is real
    )
    min_meaningful_effect: float = 0.05  # an effect confidently below this contradicts the link
