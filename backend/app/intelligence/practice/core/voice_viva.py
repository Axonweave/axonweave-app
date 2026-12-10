"""Checks the examiner question the model writes for a spoken viva. Pure standard library.

The question is spoken aloud, so it must be short and plain: one sentence, no markup, no list.
Marking reuses the teach-back rubric against the source; no audio is ever stored or sent."""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

MARKUP = re.compile(r"[<>`*_#\[\]{}|]")


@dataclass(frozen=True)
class Params:
    question_max: int = 200
    source_max: int = 2500


def parse(raw: Mapping[str, Any] | None, params: Params | None = None) -> str | None:
    p = params or Params()
    q = raw.get("question") if raw else None
    if not isinstance(q, str):
        return None
    text = " ".join(q.split())
    if not 8 <= len(text) <= p.question_max or MARKUP.search(text) or text.count("?") > 1:
        return None
    return text
