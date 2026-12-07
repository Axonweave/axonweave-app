"""Persistence for Revision Studio topics and notes. Every query is filtered by `user_id`; a subject
is only used after `owned_subject` has confirmed it belongs to the user (non-owned -> not found)."""

from __future__ import annotations

import uuid
from collections.abc import Sequence
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import case, delete, select, update
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.document import Document
from app.models.document_chunk import DocumentChunk
from app.models.knowledge import KnowledgeEdge, KnowledgeEvidence, KnowledgeNode
from app.models.learner import LearnerConceptState
from app.models.revision_studio import RevisionNote, RevisionStudioVisit, RevisionTopic
from app.models.subject import Subject
from app.models.workspace import Workspace


class RevisionStudioRepository:
    def __init__(self, db: AsyncSession) -> None:
        self._db = db

    # ownership ───────────────────────────────────────────────────────────────

    async def owned_subject(
        self, user_id: uuid.UUID, subject_id: uuid.UUID
    ) -> tuple[uuid.UUID, str] | None:
        """(workspace id, name) of a subject only if it belongs to this user."""
        row = (
            await self._db.execute(
                select(Subject.workspace_id, Subject.name)
                .join(Workspace, Workspace.id == Subject.workspace_id)
                .where(Subject.id == subject_id, Workspace.user_id == user_id)
            )
        ).first()
        return None if row is None else (row[0], row[1])

    # graph (read only) ───────────────────────────────────────────────────────

    async def concepts(self, user_id: uuid.UUID, subject_id: uuid.UUID) -> list[KnowledgeNode]:
        rows = await self._db.execute(
            select(KnowledgeNode)
            .where(
                KnowledgeNode.user_id == user_id,
                KnowledgeNode.subject_id == subject_id,
                KnowledgeNode.archived_at.is_(None),
            )
            .order_by(KnowledgeNode.id)
        )
        return list(rows.scalars())

    async def edges(
        self, user_id: uuid.UUID, node_ids: Sequence[uuid.UUID]
    ) -> list[tuple[KnowledgeEdge, str | None]]:
        """Edges whose BOTH ends are among `node_ids`, each with its best source quote."""
        if not node_ids:
            return []
        rows = await self._db.execute(
            select(KnowledgeEdge)
            .where(
                KnowledgeEdge.user_id == user_id,
                KnowledgeEdge.source_node_id.in_(node_ids),
                KnowledgeEdge.target_node_id.in_(node_ids),
            )
            .order_by(KnowledgeEdge.id)
        )
        edges = list(rows.scalars())
        quotes: dict[uuid.UUID, str] = {}
        if edges:
            ev = await self._db.execute(
                select(KnowledgeEvidence.knowledge_edge_id, KnowledgeEvidence.quote)
                .where(
                    KnowledgeEvidence.user_id == user_id,
                    KnowledgeEvidence.knowledge_edge_id.in_([e.id for e in edges]),
                    KnowledgeEvidence.stale.is_(False),
                )
                .order_by(KnowledgeEvidence.confidence.desc().nulls_last(), KnowledgeEvidence.id)
            )
            for edge_id, quote in ev.all():
                if edge_id is not None and edge_id not in quotes:
                    quotes[edge_id] = quote
        return [(e, quotes.get(e.id)) for e in edges]

    async def passages(
        self, user_id: uuid.UUID, node_ids: Sequence[uuid.UUID], per_node: int
    ) -> dict[uuid.UUID, list[KnowledgeEvidence]]:
        """The live evidence rows of each concept, definitions first, best supported first."""
        out: dict[uuid.UUID, list[KnowledgeEvidence]] = {}
        if not node_ids:
            return out
        rows = await self._db.execute(
            select(KnowledgeEvidence)
            .where(
                KnowledgeEvidence.user_id == user_id,
                KnowledgeEvidence.knowledge_node_id.in_(node_ids),
                KnowledgeEvidence.stale.is_(False),
            )
            .order_by(
                case((KnowledgeEvidence.evidence_type == "definition", 0), else_=1),
                KnowledgeEvidence.confidence.desc().nulls_last(),
                KnowledgeEvidence.id,
            )
        )
        for ev in rows.scalars():
            if ev.knowledge_node_id is None:
                continue
            group = out.setdefault(ev.knowledge_node_id, [])
            if len(group) < per_node:
                group.append(ev)
        return out

    async def chunk_texts(
        self, user_id: uuid.UUID, chunk_ids: Sequence[uuid.UUID]
    ) -> dict[uuid.UUID, str]:
        if not chunk_ids:
            return {}
        rows = await self._db.execute(
            select(DocumentChunk.id, DocumentChunk.content).where(
                DocumentChunk.user_id == user_id, DocumentChunk.id.in_(chunk_ids)
            )
        )
        return {cid: text for cid, text in rows.all()}  # noqa: C416

    async def chunk_sources(
        self, user_id: uuid.UUID, chunk_ids: Sequence[uuid.UUID]
    ) -> dict[uuid.UUID, tuple[uuid.UUID, str, int | None, int | None]]:
        """chunk id -> (document id, document name, page, slide) for the owner's chunks."""
        if not chunk_ids:
            return {}
        rows = await self._db.execute(
            select(
                DocumentChunk.id,
                Document.id,
                Document.display_name,
                DocumentChunk.page_number,
                DocumentChunk.slide_number,
            )
            .join(
                Document,
                (Document.id == DocumentChunk.document_id) & (Document.user_id == user_id),
            )
            .where(DocumentChunk.user_id == user_id, DocumentChunk.id.in_(chunk_ids))
        )
        return {cid: (did, name, page, slide) for cid, did, name, page, slide in rows.all()}

    async def states(
        self, user_id: uuid.UUID, node_ids: Sequence[uuid.UUID]
    ) -> dict[uuid.UUID, tuple[str, float | None]]:
        """Live mastery state and estimate per concept (absent = never assessed)."""
        if not node_ids:
            return {}
        rows = await self._db.execute(
            select(
                LearnerConceptState.knowledge_node_id,
                LearnerConceptState.state,
                LearnerConceptState.mastery_estimate,
            ).where(
                LearnerConceptState.user_id == user_id,
                LearnerConceptState.knowledge_node_id.in_(node_ids),
            )
        )
        return {
            n: (s, None if m is None else float(m))
            for n, s, m in rows.all()  # noqa: C416
        }

    # topics ──────────────────────────────────────────────────────────────────

    async def topics(self, user_id: uuid.UUID, subject_id: uuid.UUID) -> list[RevisionTopic]:
        rows = await self._db.execute(
            select(RevisionTopic)
            .where(RevisionTopic.user_id == user_id, RevisionTopic.subject_id == subject_id)
            .order_by(RevisionTopic.created_at, RevisionTopic.key)
        )
        return list(rows.scalars())

    async def topic(
        self, user_id: uuid.UUID, subject_id: uuid.UUID, topic_id: uuid.UUID
    ) -> RevisionTopic | None:
        return (
            await self._db.execute(
                select(RevisionTopic).where(
                    RevisionTopic.id == topic_id,
                    RevisionTopic.user_id == user_id,
                    RevisionTopic.subject_id == subject_id,
                )
            )
        ).scalar_one_or_none()

    def add_topic(self, **fields: Any) -> RevisionTopic:
        topic = RevisionTopic(**fields)
        self._db.add(topic)
        return topic

    async def delete_topics(self, user_id: uuid.UUID, topic_ids: Sequence[uuid.UUID]) -> None:
        if topic_ids:
            await self._db.execute(
                delete(RevisionTopic).where(
                    RevisionTopic.user_id == user_id, RevisionTopic.id.in_(topic_ids)
                )
            )

    async def mark_stale(self, user_id: uuid.UUID, subject_id: uuid.UUID) -> int:
        result = await self._db.execute(
            update(RevisionTopic)
            .where(
                RevisionTopic.user_id == user_id,
                RevisionTopic.subject_id == subject_id,
                RevisionTopic.status == "fresh",
            )
            .values(status="stale", updated_at=datetime.now(UTC))
        )
        return int(getattr(result, "rowcount", 0) or 0)

    async def has_topics(self, user_id: uuid.UUID, subject_id: uuid.UUID) -> bool:
        return (
            await self._db.execute(
                select(RevisionTopic.id)
                .where(RevisionTopic.user_id == user_id, RevisionTopic.subject_id == subject_id)
                .limit(1)
            )
        ).first() is not None

    # notes ───────────────────────────────────────────────────────────────────

    async def notes(self, user_id: uuid.UUID, topic_ids: Sequence[uuid.UUID]) -> list[RevisionNote]:
        if not topic_ids:
            return []
        rows = await self._db.execute(
            select(RevisionNote)
            .where(RevisionNote.user_id == user_id, RevisionNote.topic_id.in_(topic_ids))
            .order_by(RevisionNote.topic_id, RevisionNote.sort_order, RevisionNote.id)
        )
        return list(rows.scalars())

    async def note_with_topic(
        self, user_id: uuid.UUID, subject_id: uuid.UUID, note_id: uuid.UUID
    ) -> tuple[RevisionNote, RevisionTopic] | None:
        row = (
            await self._db.execute(
                select(RevisionNote, RevisionTopic)
                .join(
                    RevisionTopic,
                    (RevisionTopic.id == RevisionNote.topic_id)
                    & (RevisionTopic.user_id == RevisionNote.user_id),
                )
                .where(
                    RevisionNote.id == note_id,
                    RevisionNote.user_id == user_id,
                    RevisionTopic.subject_id == subject_id,
                )
            )
        ).first()
        return None if row is None else (row[0], row[1])

    def add_note(self, **fields: Any) -> RevisionNote:
        note = RevisionNote(**fields)
        self._db.add(note)
        return note

    async def delete_notes(self, user_id: uuid.UUID, note_ids: Sequence[uuid.UUID]) -> None:
        if note_ids:
            await self._db.execute(
                delete(RevisionNote).where(
                    RevisionNote.user_id == user_id, RevisionNote.id.in_(note_ids)
                )
            )

    # visits ──────────────────────────────────────────────────────────────────

    async def visit(self, user_id: uuid.UUID, subject_id: uuid.UUID) -> RevisionStudioVisit | None:
        return (
            await self._db.execute(
                select(RevisionStudioVisit).where(
                    RevisionStudioVisit.user_id == user_id,
                    RevisionStudioVisit.subject_id == subject_id,
                )
            )
        ).scalar_one_or_none()

    async def touch_visit(self, user_id: uuid.UUID, subject_id: uuid.UUID) -> None:
        """Record that the learner looked at the studio now (first visit creates the row)."""
        now = datetime.now(UTC)
        stmt = pg_insert(RevisionStudioVisit).values(
            id=uuid.uuid4(),
            user_id=user_id,
            subject_id=subject_id,
            first_visit_at=now,
            last_visit_at=now,
        )
        await self._db.execute(
            stmt.on_conflict_do_update(
                constraint="uq_revision_visits_user_subject", set_={"last_visit_at": now}
            )
        )

    async def flush(self) -> None:
        await self._db.flush()
