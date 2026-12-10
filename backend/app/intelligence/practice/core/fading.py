"""Hides more of a worked note as the learner's mastery rises (a cloze that fades).

Below `start_mastery` nothing is hidden. Above it the share of hidden words grows linearly up to
`max_share`. Which words are hidden is fixed by a hash of the note, so a note looks the same each
time and the learner can always reveal everything. Pure standard library."""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass

_TOKEN = re.compile(r"[A-Za-z][A-Za-z'-]*|[^A-Za-z]+")


@dataclass(frozen=True)
class Params:
    start_mastery: float = 0.4  # below this nothing is hidden
    max_share: float = 0.6  # most of the hideable words that may be hidden
    min_word_len: int = 5  # shorter words are never hidden (they are mostly glue words)


@dataclass(frozen=True)
class Segment:
    text: str
    hidden: bool


def hidden_share(mastery: float | None, params: Params) -> float:
    if mastery is None or mastery <= params.start_mastery:
        return 0.0
    span = 1.0 - params.start_mastery
    return params.max_share * min(1.0, (mastery - params.start_mastery) / span)


def _rank(salt: str, index: int, word: str) -> str:
    return hashlib.sha256(f"{salt}:{index}:{word.lower()}".encode()).hexdigest()


def fade(
    text: str, mastery: float | None, salt: str = "", params: Params | None = None
) -> list[Segment]:
    """The text split into segments; some words are marked hidden. Joining every segment's text
    gives the original text back."""
    p = params or Params()
    tokens = _TOKEN.findall(text)
    candidates = [i for i, t in enumerate(tokens) if t[0].isalpha() and len(t) >= p.min_word_len]
    count = round(hidden_share(mastery, p) * len(candidates))
    chosen = set(sorted(candidates, key=lambda i: _rank(salt, i, tokens[i]))[:count])
    return [Segment(t, i in chosen) for i, t in enumerate(tokens)]
