"""Frustration rules over recent events: rapid wrong answers, repeated doubts, an abandoned session.

Returns "none", "soft" (the tutor should be gentler and shorter) or "break" (suggest a pause).
Thresholds live in one Params object. Pure standard library; "now" is passed in."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta


@dataclass(frozen=True)
class Params:
    window_minutes: int = 15  # how far back the rules look
    rapid_ms: int = 5000  # an answer faster than this is "rapid"
    rapid_wrong_soft: int = 3  # wrong rapid answers in the window that soften the tutor
    wrong_break: int = 5  # wrong answers in a row that suggest a break
    doubts_soft: int = 4  # doubts in the window that soften the tutor
    abandon_minutes: int = 60  # an abandoned session this recently softens the tutor


@dataclass(frozen=True)
class Ev:
    kind: str
    at: datetime
    correct: bool | None = None
    latency_ms: int | None = None


@dataclass(frozen=True)
class Frustration:
    level: str  # "none", "soft" or "break"
    reasons: tuple[str, ...]  # which rules fired


def assess(events: Sequence[Ev], now: datetime, params: Params | None = None) -> Frustration:
    p = params or Params()
    recent = sorted(
        (e for e in events if now - timedelta(minutes=p.window_minutes) <= e.at <= now),
        key=lambda e: e.at,
    )
    answers = [e for e in recent if e.kind in ("answer", "recall") and e.correct is not None]
    reasons: list[str] = []
    rapid = [
        e
        for e in answers
        if e.correct is False and e.latency_ms is not None and e.latency_ms < p.rapid_ms
    ]
    if len(rapid) >= p.rapid_wrong_soft:
        reasons.append("rapid_wrong")
    streak = 0
    for e in reversed(answers):
        if e.correct:
            break
        streak += 1
    if streak >= p.wrong_break:
        reasons.append("wrong_streak")
    if sum(1 for e in recent if e.kind == "doubt") >= p.doubts_soft:
        reasons.append("repeated_doubts")
    cutoff = now - timedelta(minutes=p.abandon_minutes)
    if any(e.kind == "session_abandon" and cutoff <= e.at <= now for e in events):
        reasons.append("abandoned")
    if "wrong_streak" in reasons:
        return Frustration("break", tuple(reasons))
    return Frustration("soft" if reasons else "none", tuple(reasons))


SOFT_LINE = (
    "The learner may be frustrated. Be warm and brief, use simpler steps, and do not add pressure."
)
BREAK_LINE = SOFT_LINE + " Gently mention that a short break could help."


def instruction(f: Frustration) -> str | None:
    return {"soft": SOFT_LINE, "break": BREAK_LINE}.get(f.level)
