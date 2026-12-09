"""Spot-the-mistake: a short explanation with one deliberate flaw. Pure standard library.

The model writes the explanation (from a trusted source) and says which sentence it made wrong and
what the right sentence is. Code checks the shape; the flaw index is kept on the server until the
learner answers, and code marks the answer."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class Params:
    min_sentences: int = 3
    max_sentences: int = 6
    sentence_max: int = 220
    source_max: int = 2500


@dataclass(frozen=True)
class Exercise:
    sentences: tuple[str, ...]
    flaw_index: int
    correction: str


def _clean(v: object, limit: int) -> str | None:
    if not isinstance(v, str):
        return None
    t = " ".join(v.split())
    return t if 0 < len(t) <= limit else None


def parse(raw: Mapping[str, Any] | None, params: Params | None = None) -> Exercise | None:
    p = params or Params()
    if not raw:
        return None
    items = raw.get("sentences")
    idx = raw.get("flaw_index")
    if not isinstance(items, list) or not p.min_sentences <= len(items) <= p.max_sentences:
        return None
    cleaned = [_clean(s, p.sentence_max) for s in items]
    if any(s is None for s in cleaned) or len({str(s).lower() for s in cleaned}) != len(cleaned):
        return None
    if not isinstance(idx, int) or isinstance(idx, bool) or not 0 <= idx < len(cleaned):
        return None
    fix = _clean(raw.get("correction"), p.sentence_max)
    if fix is None or fix.lower() == str(cleaned[idx]).lower():
        return None
    return Exercise(tuple(str(s) for s in cleaned), idx, fix)


def mark(flaw_index: int, choice: int) -> bool:
    return choice == flaw_index
