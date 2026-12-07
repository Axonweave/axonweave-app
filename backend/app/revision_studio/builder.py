"""Builds and refreshes a subject's Revision Studio from its knowledge graph.

`rebuild_structure` is cheap and deterministic (no model): it keeps the topics a learner already
knows, adds new concepts, picks each topic's layout and gives every new note a grounded
fallback line so the studio is usable at once. `generate_notes` then upgrades the notes whose
source hash changed, one provider call per topic, and is only ever run by the Celery worker. A note
the learner edited is never overwritten. Nothing here logs passages, quotes or model replies.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import UTC, datetime

import structlog
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.knowledge import KnowledgeNode
from app.models.revision_studio import RevisionNote, RevisionTopic
from app.repositories.revision_studio_repository import RevisionStudioRepository
from app.revision_studio.generator import NoteGenerator
from app.revision_studio.layout import Link, choose_layout
from app.revision_studio.notes import (
    MAX_PASSAGES_PER_CONCEPT,
    MODE_FALLBACK,
    ConceptInput,
    NoteDraft,
    Passage,
    excerpt,
    fallback_note,
    note_hash,
)
from app.revision_studio.topics import Concept, ExistingTopic, plan_topics, signature

logger = structlog.get_logger(__name__)


@dataclass
class BuildResult:
    topics: int = 0
    created: int = 0
    removed: int = 0
    stale: list[uuid.UUID] = field(default_factory=list)


@dataclass
class GenerateResult:
    topics_done: int = 0
    notes_generated: int = 0
    notes_fallback: int = 0
    topics_still_stale: int = 0


class StudioBuilder:
    def __init__(self, db: AsyncSession) -> None:
        self._db = db
        self._repo = RevisionStudioRepository(db)

    # structure ───────────────────────────────────────────────────────────────

    async def rebuild_structure(self, user_id: uuid.UUID, subject_id: uuid.UUID) -> BuildResult:
        """Bring topics, layouts and note slots in line with the graph. The caller commits."""
        repo = self._repo
        nodes = await repo.concepts(user_id, subject_id)
        by_node = {n.id: n for n in nodes}
        edge_rows = await repo.edges(user_id, list(by_node))
        links = [
            Link(e.source_node_id, e.target_node_id, e.relationship_type) for e, _ in edge_rows
        ]

        topics = await repo.topics(user_id, subject_id)
        notes = await repo.notes(user_id, [t.id for t in topics])
        by_topic: dict[uuid.UUID, list[RevisionNote]] = {}
        for note in notes:
            by_topic.setdefault(note.topic_id, []).append(note)
        existing = [
            ExistingTopic(
                id=t.id,
                key=t.key,
                title=t.title,
                chapter_id=t.chapter_id,
                parent_id=t.parent_topic_id,
                concept_ids=tuple(
                    n.concept_id for n in sorted(by_topic.get(t.id, []), key=lambda x: x.sort_order)
                ),
            )
            for t in topics
        ]
        plan = plan_topics(
            [Concept(n.id, n.name, n.chapter_id) for n in nodes],
            links,
            existing,
        )

        result = BuildResult(removed=len(plan.removed))
        topic_by_id = {t.id: t for t in topics}
        row_by_key: dict[str, RevisionTopic] = {}
        for planned in plan.topics:
            row = topic_by_id.get(planned.existing_id) if planned.existing_id else None
            if row is None:
                row = repo.add_topic(
                    id=uuid.uuid4(),
                    user_id=user_id,
                    subject_id=subject_id,
                    key=planned.key,
                    title=planned.title[:200],
                    chapter_id=planned.chapter_id,
                    layout_type="cluster",
                    layout_reason="",
                    graph_signature="",
                    status="stale",
                )
                result.created += 1
            row_by_key[planned.key] = row
        await repo.flush()

        for planned in plan.topics:  # parents, once every row has an id
            row_by_key[planned.key].parent_topic_id = (
                row_by_key[planned.parent_key].id if planned.parent_key else None
            )
        await repo.flush()
        await repo.delete_topics(user_id, plan.removed)

        owner = {n.concept_id: n for n in notes}
        wanted: set[uuid.UUID] = set()
        new_concepts = [cid for p in plan.topics for cid in p.concept_ids if cid not in owner]
        first_passage = await repo.passages(user_id, new_concepts, 1)
        for planned in plan.topics:
            row = row_by_key[planned.key]
            changed = row.status == "stale"
            for index, cid in enumerate(planned.concept_ids):
                wanted.add(cid)
                kept = owner.get(cid)
                if kept is not None:
                    if kept.topic_id != row.id:
                        kept.topic_id = row.id
                        changed = True
                    kept.sort_order = index
                    continue
                node = by_node[cid]
                evidence = first_passage.get(cid, [])
                draft = fallback_note(
                    ConceptInput(
                        concept_id=cid,
                        name=node.name,
                        definition=node.definition,
                        description=node.description,
                        passages=tuple(
                            Passage(e.chunk_id, e.quote, e.quote, e.quote_hash) for e in evidence
                        ),
                    )
                )
                repo.add_note(
                    id=uuid.uuid4(),
                    user_id=user_id,
                    topic_id=row.id,
                    concept_id=cid,
                    title=draft.title,
                    body=draft.body,
                    body_source="generated",
                    generation_hash="",
                    source_chunk_id=draft.chunk_id,
                    source_quote=draft.quote,
                    sort_order=index,
                )
                changed = True

            member_links = [
                link
                for link in links
                if link.source in planned.concept_ids and link.target in planned.concept_ids
            ]
            sig = signature(planned.concept_ids, member_links)
            choice = choose_layout(planned.concept_ids, member_links)
            if sig != row.graph_signature:
                changed = True
            row.graph_signature = sig
            row.layout_type = choice.layout
            row.layout_reason = choice.reason[:200]
            if changed:
                row.status = "stale"
            if row.status == "stale":
                result.stale.append(row.id)
        await repo.flush()

        gone = [n.id for n in notes if n.concept_id not in wanted]
        await repo.delete_notes(user_id, gone)
        result.topics = len(plan.topics)
        return result

    # notes ───────────────────────────────────────────────────────────────────

    async def generate_notes(
        self,
        user_id: uuid.UUID,
        subject_id: uuid.UUID,
        generator: NoteGenerator | None,
        topic_ids: list[uuid.UUID] | None = None,
    ) -> GenerateResult:
        """Regenerate the notes of stale topics whose source hash changed. Commits per topic."""
        repo = self._repo
        out = GenerateResult()
        stale = [
            t
            for t in await repo.topics(user_id, subject_id)
            if t.status == "stale" and (topic_ids is None or t.id in topic_ids)
        ]
        if not stale:
            return out
        use_llm = generator is not None and generator.configured
        version = generator.prompt_version if generator is not None and use_llm else MODE_FALLBACK

        nodes = {n.id: n for n in await repo.concepts(user_id, subject_id)}
        notes = await repo.notes(user_id, [t.id for t in stale])
        evidence = await repo.passages(
            user_id,
            [n.concept_id for n in notes if n.concept_id in nodes],
            MAX_PASSAGES_PER_CONCEPT,
        )
        texts = await repo.chunk_texts(
            user_id, [e.chunk_id for rows in evidence.values() for e in rows if e.chunk_id]
        )

        def concept_input(node: KnowledgeNode) -> ConceptInput:
            passages = []
            for e in evidence.get(node.id, []):
                raw = texts.get(e.chunk_id) if e.chunk_id else None
                text = excerpt(raw, e.quote) if raw else e.quote
                passages.append(Passage(e.chunk_id if raw else None, text, e.quote, e.quote_hash))
            return ConceptInput(
                node.id, node.name, node.definition, node.description, tuple(passages)
            )

        for topic in stale:
            todo: list[tuple[RevisionNote, ConceptInput, str]] = []
            for note in (n for n in notes if n.topic_id == topic.id):
                node = nodes.get(note.concept_id)
                if node is None or note.body_source == "user_edited":
                    continue  # the learner's own wording is never replaced
                concept = concept_input(node)
                expected = note_hash(node.id, concept.passages, version)
                if note.generation_hash == expected:
                    continue
                if use_llm and concept.passages:
                    todo.append((note, concept, expected))
                else:
                    self._apply(note, fallback_note(concept), expected)
                    out.notes_fallback += 1

            transient = False
            if todo and generator is not None:
                drafts = await generator.generate(user_id, [c for _, c, _ in todo])
                transient = drafts is None
                for note, concept, expected in todo:
                    draft = drafts.get(concept.concept_id) if drafts else None
                    if draft is not None:
                        self._apply(note, draft, expected)
                        out.notes_generated += 1
                    else:
                        # unsupported or provider failure: grounded fallback; a failure is retried
                        self._apply(note, fallback_note(concept), "" if transient else expected)
                        out.notes_fallback += 1
            topic.status = "stale" if transient else "fresh"
            out.topics_still_stale += int(transient)
            out.topics_done += 1
            await self._db.commit()
        return out

    @staticmethod
    def _apply(note: RevisionNote, draft: NoteDraft, generation_hash: str) -> None:
        if (note.title, note.body, note.source_chunk_id, note.source_quote) != (
            draft.title,
            draft.body,
            draft.chunk_id,
            draft.quote,
        ):
            note.content_updated_at = datetime.now(UTC)  # a real change: the learner sees "New"
        note.title = draft.title
        note.body = draft.body
        note.body_source = "generated"
        note.generation_hash = generation_hash
        note.source_chunk_id = draft.chunk_id
        note.source_quote = draft.quote
