"""Mentor doubt digest: a list of titles and a status, never text. Pure.

Each doubt is reduced to the title of the conversation it came from and one word: open (not yet
checked), tried (a check question was answered wrongly) or cleared (answered correctly). Counts of
the same title are merged. Nothing from the answer, the question or the learner's words is kept."""

from __future__ import annotations

from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class Params:
    window_days: int = 7
    max_items: int = 30
    title_max: int = 80
    default_days: int = 7
    max_days: int = 30
    max_open: int = 5


STATUSES = ("open", "tried", "cleared")


def status_for(checks: Sequence[bool | None]) -> str:
    """checks: for each check of this doubt, True if answered correctly, False if wrong, None if
    not answered yet."""
    if any(c is True for c in checks):
        return "cleared"
    if any(c is False for c in checks):
        return "tried"
    return "open"


def clean_title(raw: str | None, params: Params | None = None) -> str:
    p = params or Params()
    text = " ".join((raw or "").split())[: p.title_max]
    return text or "Untitled conversation"


def build(rows: Sequence[tuple[str | None, str]], params: Params | None = None) -> dict[str, Any]:
    """rows: (conversation title, status). Open doubts come first."""
    p = params or Params()
    counts: Counter[tuple[str, str]] = Counter(
        (clean_title(t, p), s) for t, s in rows if s in STATUSES
    )
    order = {s: i for i, s in enumerate(STATUSES)}
    items = sorted(counts.items(), key=lambda kv: (order[kv[0][1]], kv[0][0]))
    return {
        "open": sum(n for (_, s), n in counts.items() if s == "open"),
        "items": [
            {"title": title, "status": status, "doubts": n}
            for (title, status), n in items[: p.max_items]
        ],
    }
