"""Celery task for Revision Studio notes. Thin: only ids travel through the broker.

Rebuilding is idempotent (the structure is recomputed from the graph and a note is regenerated only
when its source hash changed), so a repeated or redelivered message costs nothing. A failure never
touches the knowledge graph job that triggered it: topics just stay `stale` until the next refresh.
"""

from __future__ import annotations

import asyncio
import uuid
from typing import Any

import structlog
from celery import Task

from app.ai.orchestration.runtime import AiRuntime, get_ai_runtime
from app.ingestion.db import task_session_factory
from app.ingestion.worker import celery_app
from app.repositories.revision_studio_repository import RevisionStudioRepository
from app.revision_studio.builder import StudioBuilder
from app.revision_studio.dispatch import REBUILD_TASK
from app.revision_studio.generator import NoteGenerator

logger = structlog.get_logger(__name__)


class RevisionTask(Task):
    abstract = True
    max_retries = 0  # a failed provider call is retried by the next refresh, not blindly


@celery_app.task(name=REBUILD_TASK, base=RevisionTask)
def rebuild_subject(
    user_id: str, subject_id: str, runtime: AiRuntime | None = None
) -> dict[str, Any]:
    async def run() -> dict[str, Any]:
        uid, sid = uuid.UUID(user_id), uuid.UUID(subject_id)
        rt = runtime or get_ai_runtime()
        async with task_session_factory() as factory, factory() as db:
            if await RevisionStudioRepository(db).owned_subject(uid, sid) is None:
                return {"skipped": True}  # the subject was deleted since the message was queued
            builder = StudioBuilder(db)
            built = await builder.rebuild_structure(uid, sid)
            await db.commit()
            done = await builder.generate_notes(uid, sid, NoteGenerator(db, rt))
        return {
            "topics": built.topics,
            "topics_done": done.topics_done,
            "notes_generated": done.notes_generated,
            "notes_fallback": done.notes_fallback,
            "still_stale": done.topics_still_stale,
        }

    try:
        return asyncio.run(run())
    except Exception as exc:  # type name only: never a passage, quote or model reply
        logger.error("revision_rebuild_failed", error_type=type(exc).__name__)
        return {"failed": True}
