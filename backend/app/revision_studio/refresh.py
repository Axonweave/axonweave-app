"""Keeps the Revision Studio current when a subject's knowledge graph changes.

Called after a graph job has been saved and committed. It is strictly best effort: any failure is
logged (type name only) and swallowed, so a studio problem can never fail or roll back a graph job.
Only subjects that already have a studio are touched; the first build is the learner's own request.
"""

from __future__ import annotations

import uuid

import structlog
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.repositories.revision_studio_repository import RevisionStudioRepository
from app.revision_studio.dispatch import RebuildDispatcher, get_rebuild_dispatcher

logger = structlog.get_logger(__name__)


async def notify_graph_changed(
    factory: async_sessionmaker[AsyncSession],
    user_id: uuid.UUID,
    subject_id: uuid.UUID | None,
    dispatcher: RebuildDispatcher | None = None,
) -> None:
    if subject_id is None:
        return
    try:
        async with factory() as db:
            repo = RevisionStudioRepository(db)
            if not await repo.has_topics(user_id, subject_id):
                return
            await repo.mark_stale(user_id, subject_id)
            await db.commit()
        (dispatcher or get_rebuild_dispatcher()).dispatch(user_id, subject_id)
    except Exception as exc:  # never block or fail the graph job
        logger.warning("revision_studio_refresh_failed", error_type=type(exc).__name__)
