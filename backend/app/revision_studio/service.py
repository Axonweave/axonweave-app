"""Revision Studio read and write operations for the API.

Every method first proves the subject is the caller's (`owned_subject`, else a 404), then reads or
writes only rows scoped by `user_id`. Mastery is always read live from the stored concept states, so
the colours follow every quiz, flashcard or recall result. Nothing here calls a model.
"""

from __future__ import annotations

import uuid
from collections import defaultdict
from dataclasses import dataclass
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.rate_limit import RateLimiter
from app.knowledge.learner_evidence import LearnerEvidenceService
from app.models.revision_studio import LAYOUT_TYPES, RevisionNote, RevisionTopic
from app.repositories.learner_state_repository import LearnerStateRepository
from app.repositories.revision_studio_repository import RevisionStudioRepository
from app.revision_studio.builder import BuildResult, StudioBuilder
from app.revision_studio.dispatch import RebuildDispatcher
from app.revision_studio.errors import (
    StudioNoteNotFoundError,
    StudioRefreshRateLimitedError,
    StudioSubjectNotFoundError,
    StudioTopicNotFoundError,
)
from app.revision_studio.notes import clean_line
from app.revision_studio.states import NEEDS_REVIEW, note_state, summarise

REFRESH_LIMIT = 6
REFRESH_WINDOW_SECONDS = 60

# Plain-language label for each relationship type (no model needed).
RELATION_LABELS = {
    "IS_A": "kind of",
    "PART_OF": "part of",
    "PREREQUISITE_OF": "needed for",
    "DEPENDS_ON": "depends on",
    "RELATED_TO": "related",
    "CONTRASTS_WITH": "opposite of",
    "USES": "uses",
    "APPLIED_IN": "applied in",
    "EXAMPLE_OF": "example of",
}


@dataclass
class NoteView:
    note: RevisionNote
    state: str
    mastery_state: str
    mastery_estimate: float | None
    source: tuple[uuid.UUID, str, int | None, int | None] | None = None


def effective_layout(topic: RevisionTopic) -> str:
    return topic.layout_override or topic.layout_type


class RevisionStudioService:
    def __init__(
        self,
        db: AsyncSession,
        dispatcher: RebuildDispatcher | None = None,
        limiter: RateLimiter | None = None,
    ) -> None:
        self._db = db
        self._repo = RevisionStudioRepository(db)
        self._dispatcher = dispatcher
        self._limiter = limiter

    async def _require_subject(self, user_id: uuid.UUID, subject_id: uuid.UUID) -> uuid.UUID:
        found = await self._repo.owned_subject(user_id, subject_id)
        if found is None:
            raise StudioSubjectNotFoundError()
        return found[0]

    async def _views(
        self, user_id: uuid.UUID, notes: list[RevisionNote], *, with_sources: bool = False
    ) -> dict[uuid.UUID, NoteView]:
        states = await self._repo.states(user_id, [n.concept_id for n in notes])
        sources: dict[uuid.UUID, tuple[uuid.UUID, str, int | None, int | None]] = {}
        if with_sources:
            sources = await self._repo.chunk_sources(
                user_id, [n.source_chunk_id for n in notes if n.source_chunk_id]
            )
        out: dict[uuid.UUID, NoteView] = {}
        for note in notes:
            raw, estimate = states.get(note.concept_id, ("NOT_ASSESSED", None))
            out[note.id] = NoteView(
                note=note,
                state=note_state(raw),
                mastery_state=raw,
                mastery_estimate=estimate,
                source=sources.get(note.source_chunk_id) if note.source_chunk_id else None,
            )
        return out

    # overview ────────────────────────────────────────────────────────────────

    async def overview(self, user_id: uuid.UUID, subject_id: uuid.UUID) -> dict[str, Any]:
        await self._require_subject(user_id, subject_id)
        repo = self._repo
        topics = await repo.topics(user_id, subject_id)
        notes = await repo.notes(user_id, [t.id for t in topics])
        views = await self._views(user_id, notes)
        concept_topic = {n.concept_id: n.topic_id for n in notes}

        by_topic: dict[uuid.UUID, list[NoteView]] = defaultdict(list)
        for note in notes:
            by_topic[note.topic_id].append(views[note.id])
        topic_out = []
        for topic in topics:
            group = by_topic.get(topic.id, [])
            topic_out.append(
                {
                    "id": topic.id,
                    "key": topic.key,
                    "title": topic.title,
                    "chapter_id": topic.chapter_id,
                    "parent_topic_id": topic.parent_topic_id,
                    "layout_type": effective_layout(topic),
                    "status": topic.status,
                    "note_count": len(group),
                    "mastery": summarise(
                        [v.state for v in group], [v.mastery_estimate for v in group]
                    ),
                }
            )

        edges = await repo.edges(user_id, list(concept_topic))
        pair_counts: dict[tuple[uuid.UUID, uuid.UUID], int] = defaultdict(int)
        for edge, _ in edges:
            a = concept_topic.get(edge.source_node_id)
            b = concept_topic.get(edge.target_node_id)
            if a is not None and b is not None and a != b:
                pair_counts[(a, b)] += 1
        needs_review = sum(1 for v in views.values() if v.state in NEEDS_REVIEW)
        return {
            "subject_id": subject_id,
            "built": bool(topics),
            # "updating" only means something while a worker can finish the job
            "updating": any(t.status == "stale" for t in topics)
            and self._dispatcher is not None
            and self._dispatcher.available(),
            "topics": topic_out,
            "links": [
                {"from_topic_id": a, "to_topic_id": b, "count": n}
                for (a, b), n in sorted(pair_counts.items(), key=lambda kv: (str(kv[0]), kv[1]))
            ],
            "needs_review": needs_review,
            "note_count": len(notes),
        }

    # topic ───────────────────────────────────────────────────────────────────

    async def topic_detail(
        self, user_id: uuid.UUID, subject_id: uuid.UUID, topic_id: uuid.UUID
    ) -> dict[str, Any]:
        await self._require_subject(user_id, subject_id)
        topic = await self._topic(user_id, subject_id, topic_id)
        return await self._detail(user_id, subject_id, topic)

    async def _topic(
        self, user_id: uuid.UUID, subject_id: uuid.UUID, topic_id: uuid.UUID
    ) -> RevisionTopic:
        topic = await self._repo.topic(user_id, subject_id, topic_id)
        if topic is None:
            raise StudioTopicNotFoundError()
        return topic

    async def _detail(
        self, user_id: uuid.UUID, subject_id: uuid.UUID, topic: RevisionTopic
    ) -> dict[str, Any]:
        repo = self._repo
        notes = await repo.notes(user_id, [topic.id])
        views = await self._views(user_id, notes, with_sources=True)
        note_of = {n.concept_id: n.id for n in notes}
        edge_rows = await repo.edges(user_id, list(note_of))
        children = [
            t for t in await repo.topics(user_id, subject_id) if t.parent_topic_id == topic.id
        ]
        child_notes = await repo.notes(user_id, [c.id for c in children])
        counts: dict[uuid.UUID, int] = defaultdict(int)
        for n in child_notes:
            counts[n.topic_id] += 1
        return {
            "id": topic.id,
            "subject_id": subject_id,
            "key": topic.key,
            "title": topic.title,
            "parent_topic_id": topic.parent_topic_id,
            "layout_type": effective_layout(topic),
            "computed_layout": topic.layout_type,
            "layout_reason": topic.layout_reason,
            "layout_override": topic.layout_override,
            "status": topic.status,
            "updated_at": topic.updated_at,
            "notes": [views[n.id] for n in notes],
            "edges": [
                {
                    "id": edge.id,
                    "from_note_id": note_of[edge.source_node_id],
                    "to_note_id": note_of[edge.target_node_id],
                    "relation_type": edge.relationship_type,
                    "label": RELATION_LABELS.get(edge.relationship_type, "related"),
                    "confidence": None if edge.confidence is None else float(edge.confidence),
                    "source_quote": quote,
                }
                for edge, quote in edge_rows
            ],
            "sub_topics": [
                {"id": c.id, "title": c.title, "note_count": counts.get(c.id, 0)} for c in children
            ],
            "mastery": summarise(
                [v.state for v in views.values()], [v.mastery_estimate for v in views.values()]
            ),
        }

    async def set_layout(
        self,
        user_id: uuid.UUID,
        subject_id: uuid.UUID,
        topic_id: uuid.UUID,
        layout_override: str | None,
    ) -> dict[str, Any]:
        await self._require_subject(user_id, subject_id)
        topic = await self._topic(user_id, subject_id, topic_id)
        if layout_override is not None and layout_override not in LAYOUT_TYPES:
            raise StudioTopicNotFoundError()  # unreachable through the schema; never trust input
        topic.layout_override = layout_override
        await self._db.commit()
        return await self._detail(user_id, subject_id, topic)

    # notes ───────────────────────────────────────────────────────────────────

    async def edit_note(
        self, user_id: uuid.UUID, subject_id: uuid.UUID, note_id: uuid.UUID, body: str
    ) -> NoteView:
        await self._require_subject(user_id, subject_id)
        found = await self._repo.note_with_topic(user_id, subject_id, note_id)
        if found is None:
            raise StudioNoteNotFoundError()
        note, _ = found
        note.body = clean_line(body, 90)
        note.body_source = "user_edited"
        await self._db.commit()
        return (await self._views(user_id, [note], with_sources=True))[note.id]

    async def recall(
        self, user_id: uuid.UUID, subject_id: uuid.UUID, note_id: uuid.UUID, got_it: bool
    ) -> dict[str, Any]:
        """Record one "got it" or "forgot" as learner evidence and return the note's new colour
        and its topic's updated summary."""
        await self._require_subject(user_id, subject_id)
        found = await self._repo.note_with_topic(user_id, subject_id, note_id)
        if found is None:
            raise StudioNoteNotFoundError()
        note, topic = found
        node = (await LearnerStateRepository(self._db).nodes(user_id, [note.concept_id])).get(
            note.concept_id
        )
        if node is None:
            raise StudioNoteNotFoundError()
        await LearnerEvidenceService(self._db).record_recall(
            user_id,
            workspace_id=node.workspace_id,
            node_id=node.id,
            note_id=note.id,
            topic_label=topic.title,
            got_it=got_it,
        )
        view = (await self._views(user_id, [note], with_sources=True))[note.id]
        siblings = await self._repo.notes(user_id, [topic.id])
        group = await self._views(user_id, siblings)
        return {
            "note": view,
            "topic_id": topic.id,
            "mastery": summarise(
                [v.state for v in group.values()], [v.mastery_estimate for v in group.values()]
            ),
        }

    # refresh ─────────────────────────────────────────────────────────────────

    async def refresh(self, user_id: uuid.UUID, subject_id: uuid.UUID) -> dict[str, Any]:
        """Rebuild the structure now (no model) and queue note generation for the worker. Without
        a worker the studio still works with grounded fallback lines and stays `updating`."""
        await self._require_subject(user_id, subject_id)
        if self._limiter is not None:
            from fastapi import HTTPException

            try:
                await self._limiter.check(
                    f"revision-studio-refresh:{user_id}", REFRESH_LIMIT, REFRESH_WINDOW_SECONDS
                )
            except HTTPException:
                raise StudioRefreshRateLimitedError(retry_after=REFRESH_WINDOW_SECONDS) from None
        result: BuildResult = await StudioBuilder(self._db).rebuild_structure(user_id, subject_id)
        await self._db.commit()
        queued = bool(
            result.stale
            and self._dispatcher is not None
            and self._dispatcher.dispatch(user_id, subject_id)
        )
        return {
            "topics": result.topics,
            "created": result.created,
            "removed": result.removed,
            "stale": len(result.stale),
            "queued": queued,
        }
