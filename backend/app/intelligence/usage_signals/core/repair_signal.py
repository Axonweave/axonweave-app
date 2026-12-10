"""Spots when the learner had to ask again, and which explanation styles tend to need it.

Input is only counts by style: how often each style was used and how often it was followed by a
re-ask (a "repair"). Never any text. Pure standard library."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass


@dataclass(frozen=True)
class Params:
    min_uses: int = 5  # uses a style needs before its rate is trusted
    prior_uses: float = 4.0  # pseudo-uses pulling every rate toward the overall rate
    min_gap: float = 0.1  # how much lower a style's rate must be to be preferred


@dataclass(frozen=True)
class StyleScore:
    style: str
    uses: int
    repairs: int
    repair_rate: float  # smoothed share of uses followed by a re-ask


@dataclass(frozen=True)
class RepairSummary:
    styles: tuple[StyleScore, ...]
    preferred: str | None  # style needing fewest re-asks, or None when the data is too thin
    basis: str  # "history" or "default"


def summarise(
    uses: Mapping[str, int], repairs: Mapping[str, int], params: Params | None = None
) -> RepairSummary:
    params = params or Params()
    total_uses = sum(uses.values())
    overall = (
        sum(min(repairs.get(s, 0), n) for s, n in uses.items()) / total_uses if total_uses else 0.0
    )
    scores = []
    for style in sorted(uses):
        n = uses[style]
        r = min(repairs.get(style, 0), n)
        rate = (r + params.prior_uses * overall) / (n + params.prior_uses)
        scores.append(StyleScore(style, n, r, rate))
    trusted = [s for s in scores if s.uses >= params.min_uses]
    preferred = None
    if len(trusted) >= 2:
        ranked = sorted(trusted, key=lambda s: (s.repair_rate, s.style))
        if ranked[1].repair_rate - ranked[0].repair_rate >= params.min_gap:
            preferred = ranked[0].style
    return RepairSummary(
        tuple(sorted(scores, key=lambda s: (s.repair_rate, s.style))),
        preferred,
        "history" if preferred else "default",
    )
