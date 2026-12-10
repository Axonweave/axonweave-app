"""One-line reasons for suggestions, built from the numbers that produced them. No LLM.

`explain(kind, inputs)` returns a plain sentence such as "Suggested because you would recall
Fractions about 35% today and 4 other topics build on it." Unknown kinds and missing inputs fall
back to a safe general line, so a caller never fails because of a reason."""

from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import Any

FALLBACK = "Suggested from your recent activity."


def _pct(value: Any) -> str:
    return f"{round(float(value) * 100)}%"


def _plural(n: int, one: str, many: str) -> str:
    return one if n == 1 else many


def _weak_prerequisite(i: Mapping[str, Any]) -> str:
    text = (
        f"Suggested because {i['name']} comes earlier and your mastery of it is about "
        f"{_pct(i['mastery'])}"
    )
    days = i.get("days")
    if days is None:
        return text + " (you have not practised it yet)."
    return text + f", last practised {int(days)} {_plural(int(days), 'day', 'days')} ago."


def _revision_pick(i: Mapping[str, Any]) -> str:
    text = f"Suggested because you would recall {i['name']} about {_pct(i['recall'])} today"
    n = int(i.get("dependents", 0))
    if n > 0:
        text += f" and {n} other {_plural(n, 'topic builds', 'topics build')} on it"
    return text + "."


def _forgot_twice(i: Mapping[str, Any]) -> str:
    text = f"Suggested because you forgot {i['name']} {int(i['times'])} times"
    days = i.get("exam_days")
    if days is not None:
        text += f" and your exam is in {int(days)} {_plural(int(days), 'day', 'days')}"
    return text + "."


def _due_cards(i: Mapping[str, Any]) -> str:
    n = int(i["count"])
    text = f"Suggested because {n} {_plural(n, 'card is', 'cards are')} due"
    days = i.get("exam_days")
    if days is not None:
        text += f" and your exam is in {int(days)} {_plural(int(days), 'day', 'days')}"
    return text + "."


def _generic(i: Mapping[str, Any]) -> str:
    return f"Suggested because {i['reason']}." if i.get("reason") else FALLBACK


EXPLAINERS: dict[str, Callable[[Mapping[str, Any]], str]] = {
    "weak_prerequisite": _weak_prerequisite,
    "revision_pick": _revision_pick,
    "forgot_twice": _forgot_twice,
    "due_cards": _due_cards,
    "generic": _generic,
}


def explain(kind: str, inputs: Mapping[str, Any]) -> str:
    builder = EXPLAINERS.get(kind)
    if builder is None:
        return FALLBACK
    try:
        return builder(inputs)
    except (KeyError, TypeError, ValueError):
        return FALLBACK
