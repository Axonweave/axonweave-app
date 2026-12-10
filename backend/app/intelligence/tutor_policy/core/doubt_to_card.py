"""Turns a cleared doubt into the text of a flashcard. Pure standard library.

Front: a short prompt built from the selected passage. Back: the explanation the learner just read,
trimmed. Both are the learner's own material; nothing is generated. Limits match the card limits."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Params:
    front_max: int = 300
    back_max: int = 2000
    front_min: int = 5
    excerpt_chars: int = 200  # characters of the passage used in the front


def _squash(text: str) -> str:
    return " ".join(text.split())


def trim(text: str, limit: int) -> str:
    t = _squash(text)
    if len(t) <= limit:
        return t
    cut = t[: limit - 1]
    return cut[: cut.rfind(" ")].rstrip(",;:") + "…" if " " in cut else cut + "…"


def card_text(
    passage: str, explanation: str, params: Params | None = None
) -> tuple[str, str] | None:
    """(front, back) or None when there is nothing usable."""
    p = params or Params()
    excerpt = trim(passage, p.excerpt_chars)
    back = trim(explanation, p.back_max)
    if not excerpt or not back:
        return None
    front = trim(f"Explain in your own words: {excerpt}", p.front_max)
    return (front, back) if len(front) >= p.front_min else None
