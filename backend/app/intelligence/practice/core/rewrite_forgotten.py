"""Rewrite a note the learner keeps forgetting in a different style. Pure standard library.

A note is eligible after two forgotten recalls since it was last rewritten (or created). The
rewrite uses the next style that differs from the original; code checks it against the verified
source quote and never touches the learner's own note."""

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime

STYLES = ("analogy", "example", "simpler", "steps")
WORD = re.compile(r"[A-Za-z]{5,}")


@dataclass(frozen=True)
class Params:
    forgets_needed: int = 2
    body_max: int = 90  # the note length limit
    min_shared: float = 0.4  # share of the source quote's key words the rewrite must keep
    min_quote_words: int = 2  # a quote with fewer key words cannot be checked: no rewrite


def forgets_since(results: Sequence[tuple[datetime, bool]], since: datetime) -> int:
    """Forgotten recalls (correct False) at or after `since`."""
    return sum(1 for at, ok in results if at >= since and not ok)


def eligible(forgets: int, params: Params | None = None) -> bool:
    return forgets >= (params or Params()).forgets_needed


def next_style(used: Sequence[str], preferred: str | None = None) -> str:
    """The first style not used yet (a preferred one first); cycles when all are used."""
    order = [preferred, *STYLES] if preferred in STYLES else list(STYLES)
    for s in order:
        if s is not None and s not in used:
            return s
    return STYLES[len(used) % len(STYLES)]


def key_words(text: str) -> set[str]:
    return {w.lower() for w in WORD.findall(text)}


def check(rewrite: str, original: str, quote: str, params: Params | None = None) -> str | None:
    """The cleaned rewrite when it is acceptable, else None."""
    p = params or Params()
    text = " ".join(rewrite.split())
    if not text or len(text) > p.body_max or text.lower() == " ".join(original.split()).lower():
        return None
    words = key_words(quote)
    if len(words) < p.min_quote_words:
        return None
    kept = len(words & key_words(text)) / len(words)
    return text if kept >= p.min_shared else None
