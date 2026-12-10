"""Friend challenge: three multiple-choice questions, scored on the server. Pure.

Only the question text, the options and the right option are copied into a challenge. Notes,
sources, explanations and the sender's quiz are never part of it. The key never goes to the friend
before they answer."""

from __future__ import annotations

import random
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class Params:
    size: int = 3
    max_open: int = 10  # open challenges per sender
    expires_days: int = 7
    option_text_max: int = 300
    question_text_max: int = 600


@dataclass(frozen=True)
class Candidate:
    question_id: str
    text: str
    options: tuple[tuple[str, str], ...]  # (option id, text)
    correct: str


def eligible(
    question_type: str, options: Sequence[Mapping[str, Any]], correct: Sequence[str]
) -> bool:
    ids = [str(o.get("id")) for o in options if isinstance(o, Mapping)]
    return (
        question_type == "multiple_choice"
        and 2 <= len(ids) <= 6
        and len(set(ids)) == len(ids)
        and len(correct) == 1
        and correct[0] in ids
    )


def pick(cands: Sequence[Candidate], seed: str, params: Params | None = None) -> list[Candidate]:
    p = params or Params()
    if len(cands) < p.size:
        return []
    rng = random.Random(seed)  # noqa: S311  (a shuffle, not security)
    return rng.sample(sorted(cands, key=lambda c: c.question_id), p.size)


def snapshot(cands: Sequence[Candidate], params: Params | None = None) -> list[dict[str, Any]]:
    """What is stored: text, options and the right option id, trimmed. Nothing else."""
    p = params or Params()
    return [
        {
            "text": c.text[: p.question_text_max],
            "options": [{"id": i, "text": t[: p.option_text_max]} for i, t in c.options],
            "correct": c.correct,
        }
        for c in cands
    ]


def public(questions: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    """The questions a friend sees: no answer key."""
    return [{"text": q["text"], "options": list(q["options"])} for q in questions]


def score(questions: Sequence[Mapping[str, Any]], answers: Sequence[str | None]) -> int:
    return sum(
        1 for q, a in zip(questions, answers, strict=False) if a is not None and a == q["correct"]
    )
