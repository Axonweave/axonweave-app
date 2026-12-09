"""I-33: habit-window nudge scheduler. Pure.

Send a study reminder when the learner usually studies, not at a fixed time, and back off when they
ignore us. No dark patterns: a hard daily and weekly cap, quiet hours, exponential back-off, a stop
after repeated ignored nudges, and an opt-out that is always honoured.

All datetimes are the learner's LOCAL time, and `now_local`, `sent_at` and the others must all be
naive or all share one timezone.

`should_send()` checks these rules in order; the first that says no decides, and `reason` names it:
1. opted out;                          2. nothing is due;
3. stopped after `max_ignored_streak` ignored nudges in a row, until the learner opens the app on
   their own;                          4. inside quiet hours;
5. `max_per_day` already sent today;   6. `max_per_week` already sent in the last 7 days;
7. less than `min_gap_hours` since the last nudge;
8. backing off: after n ignored nudges in a row wait `backoff_base ** n` days since the last one;
9. outside the learner's best window (or more than `window_slack_minutes` before it opens), or no
   clear habit yet. Otherwise: send.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, time, timedelta

from .contracts import LearnerProfile, Params

HOURS = 24
DAYS_PER_WEEK = 7
SECONDS_PER_MINUTE = 60.0


@dataclass(frozen=True)
class Window:
    start_hour: int  # local hour the window opens
    strength: float  # share of the learner's activity inside it


@dataclass(frozen=True)
class PastNudge:
    sent_at: datetime
    opened: bool
    acted: bool = False


@dataclass(frozen=True)
class NudgeDecision:
    send: bool
    reason: str  # names the rule that decided
    next_check_at: datetime | None


@dataclass(frozen=True)
class DueSummary:
    items: int
    minutes: float
    noun: str = "card"


def best_window(profile: LearnerProfile, now_local: datetime, params: Params) -> Window | None:
    """The best run of `window_hours` hours in the activity histogram, or None when there is no
    data or the habit is too flat (`min_profile_strength`). `now_local` is accepted so callers
    use one signature everywhere; the histogram is already recency-weighted by the profile."""
    hist = profile.active_hour_histogram
    total = sum(hist)
    if len(hist) != HOURS or total <= 0:
        return None

    def share(start: int) -> float:
        return sum(hist[(start + i) % HOURS] for i in range(params.window_hours)) / total

    start = max(range(HOURS), key=lambda h: (share(h), -h))
    strength = share(start)
    return Window(start, strength) if strength >= params.min_profile_strength else None


def _at(day: datetime, hour: int) -> datetime:
    return datetime.combine(day.date(), time(hour % HOURS), tzinfo=day.tzinfo)


def _in_quiet_hours(hour: int, params: Params) -> bool:
    start, end = params.quiet_start_hour, params.quiet_end_hour
    return hour >= start or hour < end if start > end else start <= hour < end


def _ignored_streak(history: list[PastNudge], last_self_open: datetime | None) -> int:
    ordered = sorted(history, key=lambda n: n.sent_at, reverse=True)
    if ordered and last_self_open is not None and last_self_open > ordered[0].sent_at:
        return 0  # the learner came back on their own since the last nudge
    streak = 0
    for nudge in ordered:
        if nudge.opened:
            break
        streak += 1
    return streak


def should_send(
    history: list[PastNudge],
    profile: LearnerProfile,
    now_local: datetime,
    due_work: int,
    params: Params,
    opted_in: bool = True,
    last_self_open: datetime | None = None,
) -> NudgeDecision:
    if not opted_in:
        return NudgeDecision(False, "opted out", None)
    if due_work <= 0:
        return NudgeDecision(False, "nothing is due", None)

    streak = _ignored_streak(history, last_self_open)
    if streak >= params.max_ignored_streak:
        return NudgeDecision(False, f"stopped after {streak} ignored nudges in a row", None)

    if _in_quiet_hours(now_local.hour, params):
        end = _at(now_local, params.quiet_end_hour)
        if end <= now_local:
            end += timedelta(days=1)
        return NudgeDecision(False, "quiet hours", end)

    last = max((n.sent_at for n in history), default=None)
    today = sum(1 for n in history if n.sent_at.date() == now_local.date())
    if today >= params.max_per_day:
        return NudgeDecision(False, "daily cap reached", _at(now_local, 0) + timedelta(days=1))
    week_ago = now_local - timedelta(days=DAYS_PER_WEEK)
    recent = sorted(n.sent_at for n in history if n.sent_at > week_ago)
    if len(recent) >= params.max_per_week:
        free_at = recent[len(recent) - params.max_per_week] + timedelta(days=DAYS_PER_WEEK)
        return NudgeDecision(False, "weekly cap reached", free_at)
    if last is not None:
        gap_end = last + timedelta(hours=params.min_gap_hours)
        if now_local < gap_end:
            return NudgeDecision(False, "too soon after the last nudge", gap_end)
        if streak > 0:
            wait_end = last + timedelta(days=params.backoff_base**streak)
            if now_local < wait_end:
                return NudgeDecision(False, f"backing off after {streak} ignored nudges", wait_end)

    window = best_window(profile, now_local, params)
    if window is None:
        return NudgeDecision(False, "no clear study habit yet", None)
    slack = timedelta(minutes=params.window_slack_minutes)
    for offset in (-1, 0):
        opens = _at(now_local + timedelta(days=offset), window.start_hour)
        closes = opens + timedelta(hours=params.window_hours)
        if opens - slack <= now_local < closes:
            return NudgeDecision(True, "inside the learner's usual study window", None)
    opens_today = _at(now_local, window.start_hour) - slack
    next_open = opens_today if opens_today > now_local else opens_today + timedelta(days=1)
    return NudgeDecision(False, "outside the learner's usual study window", next_open)


def compose_text(summary: DueSummary) -> str:
    """Short and factual, for example "3 cards are due. About 4 minutes." No guilt, no streak
    shaming, no fake urgency."""
    if summary.items <= 0:
        return "Nothing is due right now."
    n = summary.items
    noun = summary.noun if n == 1 else f"{summary.noun}s"
    verb = "is" if n == 1 else "are"
    minutes = max(1, round(summary.minutes))
    unit = "minute" if minutes == 1 else "minutes"
    return f"{n} {noun} {verb} due. About {minutes} {unit}."


# ── simulation ───────────────────────────────────────────────────────────────

SIM_SEED = 1
DAYS = 60
DUE_PROBABILITY = 0.7  # chance a day has something due
SELF_OPEN_PROBABILITY = 0.5  # chance the learner opens the app on their own at their habit hour
OPEN_NEAR_HABIT = 0.65  # ASSUMPTION: chance a nudge sent within an hour of the habit hour is opened
OPEN_ELSEWHERE = 0.15  # ASSUMPTION: chance a nudge sent at any other time is opened
HABIT_TOLERANCE_HOURS = 1
ANNOYANCE_MIN, ANNOYANCE_MAX = 3, 8  # ASSUMPTION: hidden annoyance threshold, in "points"
WEEKLY_COMFORT = 3  # ASSUMPTION: each nudge beyond this many in a week adds a point of annoyance
FIXED_HOUR = 18
SCHEDULERS = ("fixed 18:00", "random hour", "habit-window")


def _hour_gap(a: int, b: int) -> int:
    d = abs(a - b) % HOURS
    return min(d, HOURS - d)


def simulate(seed: int = SIM_SEED, fast: bool = False) -> dict[str, object]:
    import random

    from ..sim.generate import generate_world, learner_count

    params = Params()
    world = generate_world(seed, learner_count(fast))
    start = world.start.replace(tzinfo=None)  # local naive time throughout
    stats = {name: {"sent": 0, "opened": 0, "churned": 0} for name in SCHEDULERS}
    churn_days: dict[str, list[int]] = {name: [] for name in SCHEDULERS}

    for index, learner in enumerate(world.learners):
        lid = learner.learner_id
        habit = world.truth.peak_hour_local[lid]
        counts = [0.0] * HOURS
        for e in world.events:
            if e.learner_id == lid and e.kind in ("session_start", "answer", "recall"):
                counts[(e.at + timedelta(minutes=learner.tz_offset_minutes)).hour] += 1.0
        total = sum(counts)
        profile = LearnerProfile(
            lid, tuple(c / total for c in counts), 0.0, 0.0, 0.0, params.default_session_minutes
        )
        rng = random.Random(seed * 10007 + index)  # noqa: S311  (seeded fake data)
        due = [rng.random() < DUE_PROBABILITY for _ in range(DAYS)]
        self_open = [rng.random() < SELF_OPEN_PROBABILITY for _ in range(DAYS)]
        threshold = rng.randint(ANNOYANCE_MIN, ANNOYANCE_MAX)
        random_hours = [rng.randrange(HOURS) for _ in range(DAYS)]

        for name in SCHEDULERS:
            draw = random.Random(seed * 31 + index * 7 + SCHEDULERS.index(name))  # noqa: S311
            history: list[PastNudge] = []
            annoyance = 0
            churned = False
            last_self: datetime | None = None
            for day in range(DAYS):
                for hour in range(HOURS):
                    now = start + timedelta(days=day, hours=hour)
                    if hour == habit and self_open[day]:
                        last_self = now
                    if not due[day]:
                        continue
                    if name == "fixed 18:00":
                        go = hour == FIXED_HOUR
                    elif name == "random hour":
                        go = hour == random_hours[day]
                    else:
                        go = should_send(
                            history, profile, now, 1, params, last_self_open=last_self
                        ).send
                    if not go:
                        continue
                    near = _hour_gap(hour, habit) <= HABIT_TOLERANCE_HOURS
                    opened = (not churned) and draw.random() < (
                        OPEN_NEAR_HABIT if near else OPEN_ELSEWHERE
                    )
                    history.append(PastNudge(now, opened, opened))
                    stats[name]["sent"] += 1
                    stats[name]["opened"] += int(opened)
                    week = sum(1 for n in history if n.sent_at > now - timedelta(days=7))
                    annoyance += (0 if opened else 1) + (1 if week > WEEKLY_COMFORT else 0)
                    if opened:
                        annoyance = max(0, annoyance - 1)
                    if annoyance >= threshold and not churned:
                        churned = True
                        stats[name]["churned"] += 1
                        churn_days[name].append(day)

    learners = len(world.learners)
    weeks = DAYS / 7.0
    print(f"I-33 nudges (fake data, seed {seed}, {learners} learners x {DAYS} days)")
    header = f"{'scheduler':<14} {'open rate':>10} {'per week':>9} {'churned':>8}"
    print(f"  {header} {'mean churn day':>15}")
    out: dict[str, object] = {}
    for name in SCHEDULERS:
        s = stats[name]
        rate = s["opened"] / s["sent"] if s["sent"] else 0.0
        per_week = s["sent"] / learners / weeks
        churn = s["churned"] / learners
        days = churn_days[name]
        mean_day = f"{sum(days) / len(days):.0f}" if days else "-"
        print(f"  {name:<14} {rate:>10.1%} {per_week:>9.2f} {churn:>8.0%} {mean_day:>15}")
        out[name] = {
            "open_rate": round(rate, 4),
            "per_week": round(per_week, 2),
            "churn": round(churn, 4),
            "mean_churn_day": round(sum(days) / len(days), 1) if days else None,
        }
    print("  Note: opens and annoyance follow invented assumptions in this file, not evidence.")
    return out
