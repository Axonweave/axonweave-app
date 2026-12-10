"""Language-mix setting and the prompt line it produces. Pure standard library.

The learner picks a mix (for example "Hinglish"); the tutor explains in it and keeps the subject's
key terms in their original language with a short gloss. The mix is validated, never free text
that reaches the prompt unchecked."""

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass

MIXES = {
    "english": None,
    "hinglish": "Hindi and English mixed (Hinglish, in Roman letters)",
    "hindi": "Hindi",
    "tamil_english": "Tamil and English mixed (in Roman letters)",
    "malayalam_english": "Malayalam and English mixed (in Roman letters)",
    "spanish": "Spanish",
    "french": "French",
}
TERM_OK = re.compile(r"^[\w][\w \-\(\)/,.']{0,59}$")


@dataclass(frozen=True)
class Params:
    max_terms: int = 12  # key terms added to the prompt


def valid_mix(mix: str) -> bool:
    return mix in MIXES


def clean_terms(names: Sequence[str], params: Params | None = None) -> list[str]:
    """Key terms that are short plain words (a term is data, so odd ones are dropped)."""
    p = params or Params()
    out: list[str] = []
    for n in names:
        t = " ".join(n.split())
        if TERM_OK.match(t) and t not in out:
            out.append(t)
        if len(out) >= p.max_terms:
            break
    return out


def instruction(mix: str | None, terms: Sequence[str]) -> str | None:
    label = MIXES.get(mix or "english")
    if not label:
        return None
    line = (
        f"Explain in {label}. Keep technical terms in English and add a short gloss the first time."
    )
    if terms:
        line += " Key terms of this subject: " + "; ".join(terms) + "."
    return line
