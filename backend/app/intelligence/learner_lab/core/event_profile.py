"""I-01: turn a learner's events into a profile of how they study. Pure; stores nothing.

What each part measures:
- active_hour_histogram: 24 buckets of the learner's LOCAL hours (the caller passes the
  timezone offset; the lab never guesses one). Each "session_start", "answer", "recall" or
  "revision_open" event adds `hour_decay ** age_in_days`, then the buckets are normalised to sum
  to 1 (all zeros when there is no activity).
- median_latency_ms: median time to answer over "answer" events, ignoring anything slower than
  `latency_cap_ms`. `default_latency_ms` when no answer was timed.
- hint_rate: hints used per answer over the last `profile_window_days`.
- forgetting_speed: for every concept with attempts at least `min_gap_days_for_forgetting` apart,
  the accuracy lost per day between consecutive attempts, `(previous - next) / days` where
  correct is 1 and wrong is 0, averaged per concept; the median over concepts, clamped. Too
  little data returns `default_forgetting_speed` and confidence "low".
- preferred_session_minutes: median length of "session_start" to "session_end" pairs (a start
  with no end is skipped), clamped.
"""

from __future__ import annotations

import statistics
from collections import defaultdict
from collections.abc import Sequence
from dataclasses import dataclass, replace
from datetime import datetime, timedelta

from .contracts import Event, LearnerProfile, Params

HISTOGRAM_KINDS = frozenset({"session_start", "answer", "recall", "revision_open"})
ATTEMPT_KINDS = frozenset({"answer", "recall"})
SECONDS_PER_DAY = 86400.0
MS_PER_SECOND = 1000.0
SECONDS_PER_MINUTE = 60.0
HOURS = 24


@dataclass(frozen=True)
class ProfileResult:
    profile: LearnerProfile
    forgetting_confidence: str  # "ok" or "low"
    forgetting_pairs: int  # spaced answer pairs behind the forgetting estimate


def _local_hour(at: datetime, tz_offset_minutes: int) -> int:
    return (at + timedelta(minutes=tz_offset_minutes)).hour


def _hour_histogram(
    events: Sequence[Event], now: datetime, tz_offset_minutes: int, params: Params
) -> tuple[float, ...]:
    weights = [0.0] * HOURS
    for e in events:
        if e.kind not in HISTOGRAM_KINDS:
            continue
        age_days = max(0.0, (now - e.at).total_seconds() / SECONDS_PER_DAY)
        weights[_local_hour(e.at, tz_offset_minutes)] += params.hour_decay**age_days
    total = sum(weights)
    return tuple(w / total for w in weights) if total > 0 else tuple(weights)


def _median_latency(events: Sequence[Event], params: Params) -> float:
    values = [
        e.latency_ms
        for e in events
        if e.kind == "answer" and e.latency_ms is not None and e.latency_ms <= params.latency_cap_ms
    ]
    return float(statistics.median(values)) if values else params.default_latency_ms


def _hint_rate(events: Sequence[Event], now: datetime, params: Params) -> float:
    since = now - timedelta(days=params.profile_window_days)
    answers = [e for e in events if e.kind == "answer" and since <= e.at <= now]
    return sum(e.hints_used for e in answers) / len(answers) if answers else 0.0


def _forgetting(events: Sequence[Event], params: Params) -> tuple[float, int, int]:
    """(speed, concepts used, spaced pairs used)."""
    by_concept: dict[str, list[Event]] = defaultdict(list)
    for e in events:
        if e.kind in ATTEMPT_KINDS and e.concept_id is not None and e.correct is not None:
            by_concept[e.concept_id].append(e)
    rates: list[float] = []
    pairs = 0
    for concept in sorted(by_concept):
        attempts = sorted(by_concept[concept], key=lambda e: e.at)
        drops: list[float] = []
        for before, after in zip(attempts, attempts[1:], strict=False):
            gap_days = (after.at - before.at).total_seconds() / SECONDS_PER_DAY
            if gap_days < params.min_gap_days_for_forgetting:
                continue
            drops.append((int(bool(before.correct)) - int(bool(after.correct))) / gap_days)
        if drops:
            rates.append(sum(drops) / len(drops))
            pairs += len(drops)
    if len(rates) < params.min_forgetting_concepts:
        return params.default_forgetting_speed, len(rates), pairs
    raw = statistics.median(rates)
    # Pull the learner's own estimate toward the group default, harder when the evidence is thin:
    # with n spaced pairs the estimate counts n parts and the default counts `shrink` parts.
    shrink = params.forgetting_shrink_pairs
    speed = (pairs * raw + shrink * params.default_forgetting_speed) / (pairs + shrink)
    clamped = max(params.min_forgetting_speed, min(params.max_forgetting_speed, speed))
    return clamped, len(rates), pairs


def _session_minutes(events: Sequence[Event], params: Params) -> int:
    lengths: list[float] = []
    started: datetime | None = None
    for e in sorted(events, key=lambda e: e.at):
        if e.kind == "session_start":
            started = e.at  # a start with no end is replaced by the next start
        elif e.kind == "session_end" and started is not None:
            lengths.append((e.at - started).total_seconds() / SECONDS_PER_MINUTE)
            started = None
    if not lengths:
        return params.default_session_minutes
    median = round(statistics.median(lengths))
    return max(params.min_session_minutes, min(params.max_session_minutes, median))


def build_profile_detailed(
    learner_id: str,
    events: Sequence[Event],
    now: datetime,
    params: Params,
    tz_offset_minutes: int = 0,
) -> ProfileResult:
    """The profile plus how far the forgetting estimate can be trusted."""
    mine = [e for e in events if e.learner_id == learner_id and e.at <= now]
    speed, _, pairs = _forgetting(mine, params)
    enough = pairs >= params.min_forgetting_pairs and speed != params.default_forgetting_speed
    return ProfileResult(
        profile=LearnerProfile(
            learner_id=learner_id,
            active_hour_histogram=_hour_histogram(mine, now, tz_offset_minutes, params),
            median_latency_ms=_median_latency(mine, params),
            hint_rate=_hint_rate(mine, now, params),
            forgetting_speed=speed,
            preferred_session_minutes=_session_minutes(mine, params),
        ),
        forgetting_confidence="ok" if enough else "low",
        forgetting_pairs=pairs,
    )


def build_profile(
    learner_id: str,
    events: Sequence[Event],
    now: datetime,
    params: Params,
    tz_offset_minutes: int = 0,
) -> LearnerProfile:
    return build_profile_detailed(learner_id, events, now, params, tz_offset_minutes).profile


def peak_hour(profile: LearnerProfile) -> int | None:
    """The busiest local hour, or None with no activity. Ties go to the earlier hour."""
    hist = profile.active_hour_histogram
    if not hist or max(hist) <= 0:
        return None
    return hist.index(max(hist))


def best_window_start(profile: LearnerProfile, window_hours: int) -> tuple[int, float] | None:
    """Start hour and activity share of the best run of `window_hours` hours (wraps midnight)."""
    hist = profile.active_hour_histogram
    if not hist or sum(hist) <= 0:
        return None
    best = max(
        range(HOURS),
        key=lambda h: (sum(hist[(h + i) % HOURS] for i in range(window_hours)), -h),
    )
    return best, sum(hist[(best + i) % HOURS] for i in range(window_hours))


def summarise_profile(profile: LearnerProfile, params: Params | None = None) -> str:
    """One plain-English line, for example
    "Studies mostly 21:00 to 23:00, answers in about 8 s, uses hints on 12% of questions"."""
    p = params or Params()
    window = best_window_start(profile, p.window_hours)
    if window is None:
        when = "No study pattern yet"
    elif window[1] < p.min_profile_strength:
        when = "No clear study time"
    else:
        start = window[0]
        when = f"Studies mostly {start:02d}:00 to {(start + p.window_hours) % HOURS:02d}:00"
    speed = round(profile.median_latency_ms / MS_PER_SECOND)
    hints = round(profile.hint_rate * 100)
    return f"{when}, answers in about {speed} s, uses hints on {hints}% of questions"


# ── simulation ───────────────────────────────────────────────────────────────

SIM_SEED = 1
MIN_EVENTS = 20  # learners with fewer events are left out of the peak-hour score
PEAK_TARGET = 0.8  # the success target: this share of learners within one hour of the truth
PEAK_TOLERANCE_HOURS = 1


def _heldout_brier(
    events: Sequence[Event], speed: float, split: datetime, params: Params
) -> tuple[float, int] | None:
    """Brier score of predicting later answers, and how many were predicted. After a correct answer
    the chance of being right again `gap` days later is taken as 1 - speed * gap. Only spaced pairs
    that fall after `split` are scored, so the speed is judged on answers it has never seen."""
    by_concept: dict[str, list[Event]] = defaultdict(list)
    for e in events:
        if e.kind in ATTEMPT_KINDS and e.concept_id is not None and e.correct is not None:
            by_concept[e.concept_id].append(e)
    total = 0.0
    n = 0
    for attempts in by_concept.values():
        attempts.sort(key=lambda e: e.at)
        for before, after in zip(attempts, attempts[1:], strict=False):
            gap = (after.at - before.at).total_seconds() / SECONDS_PER_DAY
            if after.at < split or gap < params.min_gap_days_for_forgetting or not before.correct:
                continue
            p = max(0.0, min(1.0, 1.0 - speed * gap))
            total += (p - int(bool(after.correct))) ** 2
            n += 1
    return (total / n, n) if n else None


HELDOUT_SPLIT = 0.6  # share of the fake timeline used to fit; the rest is predicted


def _hour_distance(a: int, b: int) -> int:
    d = abs(a - b) % HOURS
    return min(d, HOURS - d)


def simulate(seed: int = SIM_SEED, fast: bool = False) -> dict[str, object]:
    from ..sim.generate import generate_world, learner_count

    params = Params()
    world = generate_world(seed, learner_count(fast))
    now = world.start + timedelta(days=world.days)
    near = scored = 0
    errors: list[float] = []
    baseline: list[float] = []
    held: dict[str, list[float]] = {"shrunk": [], "unshrunk": [], "default": []}
    raw_params = replace(params, forgetting_shrink_pairs=0.0)
    split = world.start + timedelta(days=world.days * HELDOUT_SPLIT)
    ok_errors: list[float] = []
    for learner in world.learners:
        lid = learner.learner_id
        mine = [e for e in world.events if e.learner_id == lid]
        result = build_profile_detailed(lid, mine, now, params, learner.tz_offset_minutes)
        truth_speed = world.truth.forgetting_speed[lid]
        errors.append(abs(result.profile.forgetting_speed - truth_speed))
        baseline.append(abs(params.default_forgetting_speed - truth_speed))
        if result.forgetting_confidence == "ok":
            ok_errors.append(errors[-1])
        train = [e for e in mine if e.at < split]
        scores = {
            "shrunk": _forgetting(train, params)[0],
            "unshrunk": _forgetting(train, raw_params)[0],
            "default": params.default_forgetting_speed,
        }
        results = {k: _heldout_brier(mine, v, split, params) for k, v in scores.items()}
        if all(r is not None for r in results.values()):
            for k, r in results.items():
                assert r is not None
                held[k].append(r[0])
        if len(mine) >= MIN_EVENTS:
            scored += 1
            peak = peak_hour(result.profile)
            if peak is not None and _hour_distance(peak, world.truth.peak_hour_local[lid]) <= (
                PEAK_TOLERANCE_HOURS
            ):
                near += 1
    share = near / scored if scored else 0.0
    out: dict[str, object] = {
        "peak_hour_within_1h": f"{share:.0%} of {scored}",
        "peak_share": round(share, 4),
        "peak_target_met": share >= PEAK_TARGET,
        "forgetting_mae": round(sum(errors) / len(errors), 4),
        "forgetting_mae_if_always_default": round(sum(baseline) / len(baseline), 4),
        "forgetting_ok_confidence": f"{len(ok_errors)} of {len(errors)}",
    }
    if held["default"]:
        n = len(held["default"])
        for k, v in held.items():
            out[f"heldout_brier_{k}"] = round(sum(v) / n, 4)
        out["heldout_learners"] = n
        out["shrinkage_beats_default"] = sum(held["shrunk"]) < sum(held["default"])
    if ok_errors:
        out["forgetting_mae_ok_only"] = round(sum(ok_errors) / len(ok_errors), 4)
    print(f"I-01 event profile (fake data, seed {seed})")
    for key, value in out.items():
        print(f"  {key}: {value}")
    if share < PEAK_TARGET:
        print("  MISSED the peak-hour target; see the numbers above for how far off it is.")
    return out
