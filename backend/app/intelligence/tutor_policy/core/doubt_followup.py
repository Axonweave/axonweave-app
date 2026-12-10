"""One quick check question after a doubt is cleared. Pure standard library.

The model writes the question from the passage; code checks its shape before anything is shown or
stored, and code (never the model) marks the answer. The answer key stays on the server."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class Params:
    n_options: int = 3
    question_max: int = 240
    option_max: int = 120
    passage_max: int = 1200  # characters of the passage sent to the model


@dataclass(frozen=True)
class Check:
    question: str
    options: tuple[str, ...]
    correct_index: int


def _text(v: object, limit: int) -> str | None:
    if not isinstance(v, str):
        return None
    t = " ".join(v.split())
    return t if 0 < len(t) <= limit else None


def parse(raw: Mapping[str, Any] | None, params: Params | None = None) -> Check | None:
    """A valid Check from the model's JSON, or None when the shape is wrong."""
    p = params or Params()
    if not raw:
        return None
    q = _text(raw.get("question"), p.question_max)
    opts = raw.get("options")
    idx = raw.get("correct_index")
    if q is None or not isinstance(opts, list) or len(opts) != p.n_options:
        return None
    clean = [_text(o, p.option_max) for o in opts]
    if any(o is None for o in clean) or len({str(o).lower() for o in clean}) != p.n_options:
        return None
    if not isinstance(idx, int) or isinstance(idx, bool) or not 0 <= idx < p.n_options:
        return None
    return Check(q, tuple(str(o) for o in clean), idx)


def mark(correct_index: int, choice: int) -> bool:
    return choice == correct_index


def prompt_for(passage: str, params: Params | None = None) -> str:
    p = params or Params()
    return "Passage:\n" + passage[: p.passage_max]
