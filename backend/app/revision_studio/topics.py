"""Groups a subject's concepts into Revision Studio topics (docs/REVISION_STUDIO.md).

Pure and deterministic. Concepts are grouped by chapter first, then by how they connect, and a
topic never holds more than MAX_NOTES_PER_TOPIC concepts.

Stability matters more than tidiness: a topic that already exists keeps its key, its title and its
concepts for as long as those concepts exist. When the graph grows, a new concept joins the existing
topic it is most connected to (if that topic has room). Only a concept that cannot join anything
starts a new topic; when its neighbour is full, the new topic becomes a sub-topic of it
("see more"). Adding one document therefore never reshuffles the topics a learner already knows.
"""

from __future__ import annotations

import hashlib
import uuid
from collections import defaultdict, deque
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field

from app.models.revision_studio import MAX_NOTES_PER_TOPIC
from app.revision_studio.layout import Link

LOOSE_TITLE = "Other concepts"
LOOSE_PREFIX = "loose-"


@dataclass(frozen=True)
class Concept:
    id: uuid.UUID
    name: str
    chapter_id: uuid.UUID | None


@dataclass(frozen=True)
class ExistingTopic:
    id: uuid.UUID
    key: str
    title: str
    chapter_id: uuid.UUID | None
    parent_id: uuid.UUID | None
    concept_ids: tuple[uuid.UUID, ...]


@dataclass
class PlannedTopic:
    key: str
    title: str
    chapter_id: uuid.UUID | None
    parent_key: str | None
    concept_ids: list[uuid.UUID]
    existing_id: uuid.UUID | None = None


@dataclass
class TopicPlan:
    topics: list[PlannedTopic] = field(default_factory=list)
    removed: list[uuid.UUID] = field(default_factory=list)  # existing topics left with no concept


def signature(concept_ids: Iterable[uuid.UUID], links: Iterable[Link]) -> str:
    """Changes when the members of a topic, or the relationships between them, change."""
    members = sorted(str(c) for c in concept_ids)
    inside = set(members)
    rels = sorted(
        {
            f"{link.source}>{link.target}:{link.relationship_type}"
            for link in links
            if str(link.source) in inside and str(link.target) in inside
        }
    )
    body = "|".join(members) + "#" + "|".join(rels)
    return hashlib.sha256(body.encode("utf-8")).hexdigest()


def _new_key(
    prefix: str,
    chapter_id: uuid.UUID | None,
    concept_ids: Sequence[uuid.UUID],
    taken: set[str],
) -> str:
    seed = f"{chapter_id}|{min(map(str, concept_ids))}".encode()
    base = prefix + hashlib.sha256(seed).hexdigest()[:12]
    key, n = base, 1
    while key in taken:
        n += 1
        key = f"{base}-{n}"
    taken.add(key)
    return key


def plan_topics(
    concepts: Sequence[Concept],
    links: Sequence[Link],
    existing: Sequence[ExistingTopic],
) -> TopicPlan:
    by_id = {c.id: c for c in concepts}
    near: dict[uuid.UUID, set[uuid.UUID]] = defaultdict(set)
    for link in links:
        a, b = link.source, link.target
        if isinstance(a, uuid.UUID) and isinstance(b, uuid.UUID) and a != b:
            if a in by_id and b in by_id:
                near[a].add(b)
                near[b].add(a)

    def rank(cid: uuid.UUID) -> tuple[int, str, str]:
        return (-len(near[cid]), by_id[cid].name.lower(), str(cid))

    # 1. keep what exists: the concepts that are still in the graph stay in their topic
    members: dict[str, list[uuid.UUID]] = {}
    meta: dict[str, ExistingTopic] = {}
    assigned: set[uuid.UUID] = set()
    for topic in sorted(existing, key=lambda t: t.key):
        kept = [c for c in topic.concept_ids if c in by_id and c not in assigned]
        meta[topic.key] = topic
        members[topic.key] = kept
        assigned.update(kept)
    taken = set(meta)

    def root_key(key: str) -> str:
        parent = meta[key].parent_id if key in meta else None
        owner = {t.id: t.key for t in meta.values()}
        seen = {key}
        while parent is not None and parent in owner and owner[parent] not in seen:
            key = owner[parent]
            seen.add(key)
            parent = meta[key].parent_id
        return key

    new_topics: list[PlannedTopic] = []

    def linked(cid: uuid.UUID, group: Sequence[uuid.UUID]) -> int:
        return len(near[cid].intersection(group))

    # 2. a new concept joins the existing topic it is most connected to, if there is room
    fresh = sorted((c for c in by_id if c not in assigned), key=rank)
    leftover: list[uuid.UUID] = []
    for cid in fresh:
        chapter = by_id[cid].chapter_id
        options = [
            (linked(cid, members[k]), k)
            for k in members
            if members[k]
            and len(members[k]) < MAX_NOTES_PER_TOPIC
            and meta[k].chapter_id == chapter
            and linked(cid, members[k]) > 0
        ]
        if options:
            best = min(options, key=lambda o: (-o[0], o[1]))[1]
            members[best].append(cid)
        else:
            leftover.append(cid)

    # 3. concepts that join nothing: group them by connection, per chapter
    by_chapter: dict[uuid.UUID | None, list[uuid.UUID]] = defaultdict(list)
    for cid in leftover:
        by_chapter[by_id[cid].chapter_id].append(cid)

    def keep_room(chapter: uuid.UUID | None) -> list[str]:
        return [
            k
            for k in sorted(members)
            if k.startswith(LOOSE_PREFIX)
            and members[k]
            and len(members[k]) < MAX_NOTES_PER_TOPIC
            and meta[k].chapter_id == chapter
        ]

    for chapter in sorted(by_chapter, key=str):
        pool = sorted(by_chapter[chapter], key=rank)
        left = set(pool)
        singles: list[uuid.UUID] = []
        for start in pool:
            if start not in left:
                continue
            comp: list[uuid.UUID] = []
            queue = deque([start])
            left.discard(start)
            while queue:  # breadth-first, so each chunk stays connected where it can
                node = queue.popleft()
                comp.append(node)
                for nxt in sorted(near[node] & left, key=rank):
                    left.discard(nxt)
                    queue.append(nxt)
            if len(comp) == 1 and not near[comp[0]]:
                singles.append(comp[0])
                continue
            # a component next to a topic that is full becomes its sub-topic
            anchor = None
            for cid in comp:
                for k, group in members.items():
                    if group and meta[k].chapter_id == chapter and linked(cid, group) > 0:
                        anchor = root_key(k)
                        break
                if anchor:
                    break
            parent_key = anchor
            for i in range(0, len(comp), MAX_NOTES_PER_TOPIC):
                chunk = comp[i : i + MAX_NOTES_PER_TOPIC]
                key = _new_key("t-", chapter, chunk, taken)
                new_topics.append(
                    PlannedTopic(
                        key=key,
                        title=by_id[min(chunk, key=rank)].name,
                        chapter_id=chapter,
                        parent_key=parent_key,
                        concept_ids=chunk,
                    )
                )
                if parent_key is None:
                    parent_key = key  # the first chunk is the parent of the rest
        for cid in singles:  # unlinked concepts share "Other concepts" topics
            room = keep_room(chapter)
            if room:
                members[room[0]].append(cid)
                continue
            open_new = next(
                (
                    t
                    for t in new_topics
                    if t.key.startswith(LOOSE_PREFIX)
                    and t.chapter_id == chapter
                    and len(t.concept_ids) < MAX_NOTES_PER_TOPIC
                ),
                None,
            )
            if open_new is not None:
                open_new.concept_ids.append(cid)
            else:
                new_topics.append(
                    PlannedTopic(
                        key=_new_key(LOOSE_PREFIX, chapter, [cid], taken),
                        title=LOOSE_TITLE,
                        chapter_id=chapter,
                        parent_key=None,
                        concept_ids=[cid],
                    )
                )

    # 4. assemble: existing topics (even when unchanged) first, then the new ones
    plan = TopicPlan()
    gone_ids = {meta[k].id for k in meta if not members[k]}
    gone_keys = {k for k in meta if not members[k]}
    for key in sorted(meta):
        if not members[key]:
            plan.removed.append(meta[key].id)
            continue
        topic = meta[key]
        parent_key = None
        if topic.parent_id is not None and topic.parent_id not in gone_ids:
            parent_key = next((k for k, t in meta.items() if t.id == topic.parent_id), None)
            if parent_key in gone_keys:
                parent_key = None
        plan.topics.append(
            PlannedTopic(
                key=key,
                title=topic.title,
                chapter_id=topic.chapter_id,
                parent_key=parent_key,
                concept_ids=members[key],
                existing_id=topic.id,
            )
        )
    plan.topics.extend(new_topics)
    for planned in plan.topics:
        inside = set(planned.concept_ids)

        def hubs_first(c: uuid.UUID, inside: set[uuid.UUID] = inside) -> tuple[int, str, str]:
            return (-len(near[c] & inside), by_id[c].name.lower(), str(c))

        planned.concept_ids = sorted(planned.concept_ids, key=hubs_first)
    return plan
