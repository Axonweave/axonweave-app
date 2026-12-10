"""Fits the review scheduler's target retention to how this learner actually remembers.

The scheduler aims to have a card recalled with probability `target` when it comes due. Among the
learner's reviews of cards that came due about on time, the share they got right shows whether they
forget faster or slower than the target assumes. If they are right less often than the target, cards
should come back sooner (a higher target); if more often, later. The change is small, capped, and
used only once there are enough reviews; below that the default target is used and says so.
Pure standard library."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass


@dataclass(frozen=True)
class Params:
    min_reviews: int = 60  # on-time reviews needed before the learner's own history is used
    on_time_share: float = 0.8  # a review counts as on time when elapsed >= this share of scheduled
    gain: float = 0.5  # how much of the gap between target and observed is corrected
    max_shift: float = 0.05  # the most the target may move either way
    min_retention: float = 0.80  # never aim lower than this
    max_retention: float = 0.95  # never aim higher than this


@dataclass(frozen=True)
class Review:
    rating: str  # "again", "hard", "good" or "easy"
    elapsed_days: int
    scheduled_days: int
    was_review_state: bool  # the card was already in the review state, not new or learning


@dataclass(frozen=True)
class Fit:
    retention: float  # the target retention to schedule with
    basis: str  # "history" or "default"
    reviews: int  # on-time reviews behind the fit
    observed: float | None  # share of those that were recalled


def fit_retention(reviews: Sequence[Review], default: float, params: Params | None = None) -> Fit:
    p = params or Params()
    usable = [
        r
        for r in reviews
        if r.was_review_state
        and r.scheduled_days > 0
        and r.elapsed_days >= p.on_time_share * r.scheduled_days
    ]
    if len(usable) < p.min_reviews:
        return Fit(default, "default", len(usable), None)
    observed = sum(1 for r in usable if r.rating != "again") / len(usable)
    shift = max(-p.max_shift, min(p.max_shift, p.gain * (default - observed)))
    retention = max(p.min_retention, min(p.max_retention, default + shift))
    return Fit(retention, "history", len(usable), observed)
