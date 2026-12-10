"""Shared revision maps: a read-only snapshot of titles and links. Pure.

The snapshot holds topic and note titles and how notes link. Note text is included only when the
learner chose to include it. Real ids are replaced by small numbers so nothing in it points back to
the learner's data."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class Params:
    max_topics: int = 60
    max_notes: int = 400
    body_max: int = 1000
    max_open: int = 10
    default_days: int = 7
    max_days: int = 30


@dataclass(frozen=True)
class Topic:
    id: str
    title: str
    layout: str


@dataclass(frozen=True)
class Note:
    id: str
    topic_id: str
    title: str
    body: str


@dataclass(frozen=True)
class Link:
    source_note: str
    target_note: str
    relation: str


def build(
    name: str,
    topics: Sequence[Topic],
    notes: Sequence[Note],
    links: Sequence[Link],
    include_notes: bool,
    params: Params | None = None,
) -> dict[str, Any]:
    p = params or Params()
    kept_topics = list(topics)[: p.max_topics]
    topic_no = {t.id: i for i, t in enumerate(kept_topics)}
    kept_notes = [n for n in notes if n.topic_id in topic_no][: p.max_notes]
    note_no = {n.id: i for i, n in enumerate(kept_notes)}
    return {
        "name": name,
        "includes_notes": include_notes,
        "topics": [
            {"no": topic_no[t.id], "title": t.title, "layout": t.layout} for t in kept_topics
        ],
        "notes": [
            {
                "no": note_no[n.id],
                "topic": topic_no[n.topic_id],
                "title": n.title,
                "body": n.body[: p.body_max] if include_notes else None,
            }
            for n in kept_notes
        ],
        "links": [
            {"from": note_no[k.source_note], "to": note_no[k.target_note], "relation": k.relation}
            for k in links
            if k.source_note in note_no and k.target_note in note_no
        ],
    }


def clamp_days(days: int | None, params: Params | None = None) -> int:
    p = params or Params()
    return max(1, min(p.max_days, days if days is not None else p.default_days))


def is_valid(snapshot: Mapping[str, Any]) -> bool:
    return all(k in snapshot for k in ("name", "topics", "notes", "links"))
