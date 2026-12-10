"""I-21: try-first hint gating. Pure.

Before the tutor gives a full explanation, ask the learner to try first and give help in levels.
How strict to be depends on the learner and the situation, so the tutor does not become an answer
machine. This is a nudge toward trying, not a lock: `allow_skip` is always true.

Levels, from least to most help: ASK_TO_TRY, NUDGE, HINT, WORKED_STEP, FULL_ANSWER.

`decide()` runs an ordered list of rules; the first one that matches decides:
1. Exam mode: never go past NUDGE (ASK_TO_TRY for a fresh question, NUDGE once the learner has
   tried, asked or been stuck).
2. Explicit demand: the learner asked for the answer and has already had at least
   `max_hints_before_answer` hints. Only now is FULL_ANSWER allowed.
3. Doubt popup (the learner already selected text and asked): skip ASK_TO_TRY. Start at NUDGE, or
   at HINT when mastery is below `struggle_mastery`; then climb as below.
4. Brand new question (no attempts, no hints, not stuck): ASK_TO_TRY, unless mastery is below
   `struggle_mastery` and the learner's hint rate is at least `high_hint_rate`, then NUDGE.
5. Otherwise climb from that start: one level per failed attempt, one more if the learner asked
   for the answer, one more if `seconds_since_question` is over `stuck_seconds`, but never more
   than one level beyond the help already given (`hints_already + 1` steps), so help rises one
   level at a time. WORKED_STEP is the ceiling here; FULL_ANSWER only comes from rule 2.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from enum import IntEnum

from .contracts import LearnerProfile, Params


class HintLevel(IntEnum):
    ASK_TO_TRY = 0
    NUDGE = 1
    HINT = 2
    WORKED_STEP = 3
    FULL_ANSWER = 4


@dataclass(frozen=True)
class Situation:
    concept_mastery: float | None
    concept_confidence: float
    attempts_this_question: int
    seconds_since_question: float
    hints_already: int
    is_exam_mode: bool
    learner_asked_for_answer: bool  # they explicitly demanded the answer
    is_doubt_popup: bool


@dataclass(frozen=True)
class Decision:
    level: HintLevel
    reason: str
    allow_skip: bool


def _struggling(s: Situation, params: Params) -> bool:
    return s.concept_mastery is not None and s.concept_mastery < params.struggle_mastery


def _stuck(s: Situation, params: Params) -> bool:
    return s.seconds_since_question > params.stuck_seconds


def _climb(start: HintLevel, s: Situation, params: Params) -> tuple[HintLevel, int]:
    """(level, steps taken) after failed attempts, a demand and being stuck, one level at a time."""
    steps = s.attempts_this_question
    steps += 1 if s.learner_asked_for_answer else 0
    steps += 1 if _stuck(s, params) else 0
    steps = max(0, min(steps, s.hints_already + 1))
    level = min(start + steps, HintLevel.WORKED_STEP)
    return HintLevel(level), steps


def _rule_exam(s: Situation, p: LearnerProfile, params: Params) -> Decision | None:
    if not s.is_exam_mode:
        return None
    tried = s.attempts_this_question > 0 or s.learner_asked_for_answer or _stuck(s, params)
    level = HintLevel.NUDGE if tried else HintLevel.ASK_TO_TRY
    return Decision(level, "exam mode: no help beyond a nudge", True)


def _rule_demand(s: Situation, p: LearnerProfile, params: Params) -> Decision | None:
    if s.learner_asked_for_answer and s.hints_already >= params.max_hints_before_answer:
        return Decision(
            HintLevel.FULL_ANSWER,
            f"asked for the answer after {s.hints_already} hints",
            True,
        )
    return None


def _rule_doubt(s: Situation, p: LearnerProfile, params: Params) -> Decision | None:
    if not s.is_doubt_popup:
        return None
    start = HintLevel.HINT if _struggling(s, params) else HintLevel.NUDGE
    level, _ = _climb(start, s, params)
    why = "weak concept" if start == HintLevel.HINT else "learner already asked"
    return Decision(level, f"doubt popup, starts at {start.name.lower()} ({why})", True)


def _rule_new_question(s: Situation, p: LearnerProfile, params: Params) -> Decision | None:
    if s.attempts_this_question > 0 or s.hints_already > 0 or _stuck(s, params):
        return None
    if _struggling(s, params) and p.hint_rate >= params.high_hint_rate:
        return Decision(HintLevel.NUDGE, "new question, weak concept and often needs hints", True)
    return Decision(HintLevel.ASK_TO_TRY, "new question: try it first", True)


def _rule_climb(s: Situation, p: LearnerProfile, params: Params) -> Decision | None:
    start = (
        HintLevel.NUDGE
        if _struggling(s, params) and p.hint_rate >= params.high_hint_rate
        else HintLevel.ASK_TO_TRY
    )
    level, steps = _climb(start, s, params)
    return Decision(
        level,
        f"{s.attempts_this_question} failed attempts, {s.hints_already} hints given: "
        f"{steps} level{'s' if steps != 1 else ''} up",
        True,
    )


RULES: tuple[Callable[[Situation, LearnerProfile, Params], Decision | None], ...] = (
    _rule_exam,
    _rule_demand,
    _rule_doubt,
    _rule_new_question,
    _rule_climb,
)


def decide(situation: Situation, profile: LearnerProfile, params: Params) -> Decision:
    for rule in RULES:
        decision = rule(situation, profile, params)
        if decision is not None:
            return decision
    raise AssertionError("the last rule always matches")  # pragma: no cover


INSTRUCTIONS: dict[HintLevel, str] = {
    HintLevel.ASK_TO_TRY: (
        "Do not reveal the answer or any hint. Ask the learner to try it first and say what "
        "they think."
    ),
    HintLevel.NUDGE: (
        "Do not reveal the answer. Ask one guiding question that points to the key idea."
    ),
    HintLevel.HINT: "Give one small hint. Do not give the answer or the final result.",
    HintLevel.WORKED_STEP: (
        "Show only the next step of the solution, then ask the learner to carry on."
    ),
    HintLevel.FULL_ANSWER: (
        "Give the full answer with a short explanation, then check the learner understood."
    ),
}
SKIP_NOTE = " If the learner wants to skip this question, let them."


def render_instruction(decision: Decision) -> str:
    """A short line a prompt template can include."""
    note = SKIP_NOTE if decision.allow_skip else ""
    return INSTRUCTIONS[decision.level] + note


# ── simulation ───────────────────────────────────────────────────────────────

SIM_SEED = 1
EPISODES_PER_CONCEPT = 5  # questions each fake learner meets per concept
MAX_ROUNDS = 8
ASKS_FOR_ANSWER_AFTER = 2  # the fake learner demands the answer after this many failed attempts
STRUGGLING_SKILL = 0.4  # skill below this is reported as the "struggling" group


def simulate(seed: int = SIM_SEED, fast: bool = False) -> dict[str, object]:
    import random

    from ..sim import generate as g

    params = Params()
    world = g.generate_world(seed, g.learner_count(fast))
    rng = random.Random(seed)  # noqa: S311  (seeded fake data, not security)

    def policy_gain(skill: float, profile: LearnerProfile) -> float:
        attempts = hints = 0
        for _ in range(MAX_ROUNDS):
            situation = Situation(
                concept_mastery=skill,  # simplification: the policy sees the true skill
                concept_confidence=1.0,
                attempts_this_question=attempts,
                seconds_since_question=attempts * g.SECONDS_PER_ATTEMPT,
                hints_already=hints,
                is_exam_mode=False,
                learner_asked_for_answer=attempts >= ASKS_FOR_ANSWER_AFTER,
                is_doubt_popup=False,
            )
            level = decide(situation, profile, params).level
            tried = attempts > 0
            if level == HintLevel.FULL_ANSWER:
                table = g.GAIN_AFTER_TRYING if tried else g.GAIN_WITHOUT_TRYING
                return table[level]
            if rng.random() < g.attempt_success_probability(skill, int(level)):
                return g.GAIN_AFTER_TRYING[level]
            attempts += 1
            hints += 1 if level >= HintLevel.NUDGE else 0
        return 0.0

    def always_full(skill: float, profile: LearnerProfile) -> float:
        return g.GAIN_WITHOUT_TRYING[HintLevel.FULL_ANSWER]

    def always_try(skill: float, profile: LearnerProfile) -> float:
        if rng.random() < g.attempt_success_probability(skill, int(HintLevel.ASK_TO_TRY)):
            return g.GAIN_AFTER_TRYING[HintLevel.ASK_TO_TRY]
        if rng.random() < g.GAVE_UP_PROBABILITY:
            return 0.0
        return g.GAIN_AFTER_GIVING_UP_THEN_ASKING

    policies = (
        ("always full answer", always_full),
        ("always ask to try", always_try),
        ("try-first policy", policy_gain),
    )
    totals: dict[str, list[float]] = {name: [] for name, _ in policies}
    low: dict[str, list[float]] = {name: [] for name, _ in policies}
    for learner in world.learners:
        lid = learner.learner_id
        profile = LearnerProfile(
            lid,
            (0.0,) * 24,
            0.0,
            world.truth.hint_propensity[lid],
            0.0,
            params.default_session_minutes,
        )
        for concept in world.concepts:
            skill = world.truth.skill[lid][concept.concept_id]
            for _ in range(EPISODES_PER_CONCEPT):
                for name, policy in policies:
                    gain = policy(skill, profile)
                    totals[name].append(gain)
                    if skill < STRUGGLING_SKILL:
                        low[name].append(gain)

    print(f"I-21 try-first (fake data, seed {seed}, assumption-based learning model)")
    print(f"  {'policy':<20} {'mean gain':>10} {'struggling':>11}")
    out: dict[str, object] = {}
    for name, _ in policies:
        mean = sum(totals[name]) / len(totals[name])
        mean_low = sum(low[name]) / len(low[name]) if low[name] else 0.0
        print(f"  {name:<20} {mean:>10.3f} {mean_low:>11.3f}")
        out[name] = round(mean, 3)
    print("  Note: gains come from invented assumptions in sim/generate.py. This only shows the")
    print("  policy behaves sensibly under them; it does not show real learners learn more.")
    return out
