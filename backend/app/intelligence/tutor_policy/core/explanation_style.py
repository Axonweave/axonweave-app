"""The explanation style a learner usually picks in the doubt popup. Counts only, no text.

The most-picked style wins once it has enough picks; a tie is broken by the repair signal (the
style that needed the fewest re-asks). Pure standard library."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass

STYLES = ("simpler", "analogy", "example", "step_by_step")
LINES = {
    "simpler": "Start with the simplest wording, short sentences and no jargon.",
    "analogy": "Start with an everyday analogy, then connect it to the idea.",
    "example": "Start with a concrete worked example, then state the idea.",
    "step_by_step": "Start by breaking the answer into small numbered steps.",
}


@dataclass(frozen=True)
class Params:
    min_picks: int = 4  # picks in total before a style is used


def preferred(
    picks: Mapping[str, int], repair_preferred: str | None = None, params: Params | None = None
) -> str | None:
    p = params or Params()
    counts = {s: picks.get(s, 0) for s in STYLES}
    if sum(counts.values()) < p.min_picks:
        return None
    top = max(counts.values())
    leaders = [s for s in STYLES if counts[s] == top]
    if len(leaders) == 1:
        return leaders[0]
    if repair_preferred in leaders:
        return repair_preferred
    return leaders[0]


def instruction(style: str | None) -> str | None:
    return LINES.get(style) if style else None
