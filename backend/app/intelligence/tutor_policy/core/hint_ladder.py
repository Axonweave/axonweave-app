"""A hint ladder: nudge, then a stronger hint, then a worked step, then the answer.

Given the levels of the hints the tutor has recently given, decide the next level: stay on a level
until it has been used `per_level_limit` times, then move up one. The ladder only ever moves up
within a stretch of help, and asking for the answer always skips to the top."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass


@dataclass(frozen=True)
class Params:
    per_level_limit: int = 1  # times a level is used before the next one (1 = climb every time)
    max_level: int = 4  # the full answer


def ladder_level(recent_levels: Sequence[int], params: Params | None = None) -> int | None:
    """The level the ladder asks for next, or None when there has been no recent help (the hint
    policy alone decides). `recent_levels` is oldest first."""
    p = params or Params()
    if not recent_levels:
        return None
    top = max(recent_levels)
    uses = sum(1 for x in recent_levels if x == top)
    return min(top + 1, p.max_level) if uses >= p.per_level_limit else top
