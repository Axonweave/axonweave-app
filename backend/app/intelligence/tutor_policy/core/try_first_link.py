"""Rules that connect the "try first" hint policy to the tutor. Pure standard library.

The hint policy decides a level. These rules decide whether the learner's setting lets that level
shape the tutor's reply, and spot a plain request for the answer. They never lock the learner out:
asking for the answer always gets it."""

from __future__ import annotations

from dataclasses import dataclass

MODES = ("on", "light", "off")
DEFAULT_MODE = "light"
FULL_ANSWER = 4  # the policy's highest level
DEMAND_PHRASES = (
    "show me the answer",
    "just tell me",
    "give me the answer",
    "tell me the answer",
    "i give up",
    "skip the hints",
)


@dataclass(frozen=True)
class Params:
    light_max_level: int = 1  # "light" only applies the policy for asking to try and nudges
    link_max_level: int = 3  # the "Show me the answer" link is offered below this level


def valid_mode(mode: str) -> bool:
    return mode in MODES


def demands_answer(text: str) -> bool:
    """True when the message plainly asks for the answer (case and spacing ignored)."""
    lowered = " ".join(text.lower().split())
    return any(p in lowered for p in DEMAND_PHRASES)


def should_apply(mode: str, level: int, params: Params | None = None) -> bool:
    p = params or Params()
    if mode == "off":
        return False
    if mode == "light":
        return level <= p.light_max_level
    return True


def needs_link(level: int | None, params: Params | None = None) -> bool:
    """Whether the learner should see a "Show me the answer" link after this reply."""
    p = params or Params()
    return level is not None and level <= p.link_max_level
