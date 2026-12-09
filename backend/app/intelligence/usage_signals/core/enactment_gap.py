"""Notices when the learner reads explanations but never practises.

Rule over event kinds and times only: several tutor explanations in a recent window with no answer,
recall or quiz after the first of them, and no offer made recently. Pure standard library."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta

EXPLAIN_KINDS = frozenset({"tutor_message"})
PRACTICE_KINDS = frozenset({"answer", "recall"})
OFFER_KIND = "enactment_offer"


@dataclass(frozen=True)
class Params:
    window_minutes: int = 10  # time after an explanation in which practice counts as acting on it
    max_age_minutes: int = 90  # explanations older than this are ignored
    min_explanations: int = 2  # explanations needed before the pattern counts
    cooldown_hours: int = 6  # at most one offer per session; a session is roughly this long


@dataclass(frozen=True)
class Mark:
    kind: str
    at: datetime


@dataclass(frozen=True)
class Decision:
    offer: bool
    reason: str  # fixed token: "offer", "recent_offer", "not_enough_explanations", "practised"


def decide(marks: Sequence[Mark], now: datetime, params: Params | None = None) -> Decision:
    params = params or Params()
    if any(
        m.kind == OFFER_KIND and now - m.at < timedelta(hours=params.cooldown_hours) for m in marks
    ):
        return Decision(False, "recent_offer")
    since = now - timedelta(minutes=params.max_age_minutes)
    explained = sorted(m.at for m in marks if m.kind in EXPLAIN_KINDS and since <= m.at <= now)
    if len(explained) < params.min_explanations:
        return Decision(False, "not_enough_explanations")
    first = explained[0]
    if any(m.kind in PRACTICE_KINDS and m.at >= first for m in marks):
        return Decision(False, "practised")
    if now - explained[-1] < timedelta(minutes=params.window_minutes):
        return Decision(False, "still_reading")  # give them time before nudging
    return Decision(True, "offer")
