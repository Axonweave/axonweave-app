"""The learner's own corrections to their map, merged over the extracted links. Pure.

The extracted graph is never changed. A choice is one of: accept (keep), reject (hide), add (a
link the learner drew). Any choice may carry a reworded label. This merges the two for display."""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass

ACTIONS = ("accept", "reject", "add")
LABEL_MAX = 120
_CONTROL = re.compile(r"[\x00-\x1f\x7f]")


@dataclass(frozen=True)
class Link:
    source: str
    target: str
    relation: str


@dataclass(frozen=True)
class Choice:
    id: str
    link: Link
    action: str
    label: str | None


@dataclass(frozen=True)
class Merged:
    link: Link
    origin: str  # "extracted" or "learner"
    status: str  # "extracted", "accepted", "rejected" or "added"
    label: str | None
    choice_id: str | None


def clean_label(raw: str | None) -> str | None:
    """A reworded label: control characters removed, trimmed, limited; empty means none."""
    if raw is None:
        return None
    text = " ".join(_CONTROL.sub(" ", raw).split())[:LABEL_MAX]
    return text or None


def merge(extracted: Sequence[Link], choices: Sequence[Choice]) -> list[Merged]:
    by_link: Mapping[Link, Choice] = {c.link: c for c in choices}
    out: list[Merged] = []
    seen: set[Link] = set()
    for link in extracted:
        seen.add(link)
        c = by_link.get(link)
        if c is None:
            out.append(Merged(link, "extracted", "extracted", None, None))
        elif c.action == "reject":
            out.append(Merged(link, "extracted", "rejected", c.label, c.id))
        else:
            out.append(Merged(link, "extracted", "accepted", c.label, c.id))
    for c in choices:
        if c.action == "add" and c.link not in seen:
            out.append(Merged(c.link, "learner", "added", c.label, c.id))
    return out
