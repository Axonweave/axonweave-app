"""A rough reading level from simple statistics of the learner's own questions.

Statistics only: average word length, share of long words and words per question. The text is
counted and dropped; only the estimate is used. Pure standard library."""

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass

WORD = re.compile(r"[A-Za-z]+")
LINES = {
    "simple": "Write at a simple reading level: short sentences, common words, define any term.",
    "advanced": "The learner reads at an advanced level: be precise and use the proper terms.",
}


@dataclass(frozen=True)
class Params:
    min_questions: int = 6  # questions needed before an estimate
    min_words: int = 40  # words needed in total
    long_word_chars: int = 9
    simple_score: float = 0.28  # score at or below this is "simple"
    advanced_score: float = 0.52  # score at or above this is "advanced"


@dataclass(frozen=True)
class Level:
    level: str  # "simple", "standard" or "advanced"
    score: float | None
    basis: str  # "history" or "default"


def estimate(questions: Sequence[str], params: Params | None = None) -> Level:
    p = params or Params()
    words_per = [WORD.findall(q) for q in questions]
    words = [w for ws in words_per for w in ws]
    if len(questions) < p.min_questions or len(words) < p.min_words:
        return Level("standard", None, "default")
    avg_len = sum(len(w) for w in words) / len(words)
    long_share = sum(1 for w in words if len(w) >= p.long_word_chars) / len(words)
    avg_words = len(words) / len(questions)
    # 0..1: longer words, more long words and longer questions all push it up.
    score = (
        0.4 * min(1.0, max(0.0, (avg_len - 3.5) / 3.0))
        + 0.3 * min(1.0, long_share / 0.2)
        + 0.3 * min(1.0, avg_words / 30.0)
    )
    level = (
        "simple"
        if score <= p.simple_score
        else "advanced"
        if score >= p.advanced_score
        else "standard"
    )
    return Level(level, round(score, 3), "history")


def instruction(level: Level) -> str | None:
    return LINES.get(level.level)
