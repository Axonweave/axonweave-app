"""How a one-to-five "how do you feel?" tap should change a study session. Pure standard library."""

from __future__ import annotations

from dataclasses import dataclass

LEVELS = (1, 2, 3, 4, 5)


@dataclass(frozen=True)
class Params:
    low_level: int = 2  # this level or lower counts as tired
    low_factor: float = 0.6  # session length multiplier when tired
    mid_factor: float = 1.0  # session length multiplier for an ordinary day
    high_factor: float = 1.2  # session length multiplier when energetic
    high_level: int = 5  # this level counts as energetic
    max_age_hours: int = 12  # a tap older than this no longer describes how they feel


@dataclass(frozen=True)
class Advice:
    level: int | None
    minutes_factor: float  # multiply a planned session length by this
    ease: bool  # tutor and composer should go easier (shorter, simpler, more review)


NEUTRAL = Advice(None, 1.0, False)


def valid_level(level: int) -> bool:
    return level in LEVELS


def advise(level: int | None, params: Params | None = None) -> Advice:
    """Advice for a level; neutral when there is no (valid) tap."""
    p = params or Params()
    if level is None or not valid_level(level):
        return NEUTRAL
    if level <= p.low_level:
        return Advice(level, p.low_factor, True)
    if level >= p.high_level:
        return Advice(level, p.high_factor, False)
    return Advice(level, p.mid_factor, False)
