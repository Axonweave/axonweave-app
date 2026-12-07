"""Hands Revision Studio rebuilds to the Celery broker. The API never writes notes itself.

Best effort: with no broker, or when it is down, the topics simply stay `stale` and the next refresh
(or graph change) tries again. Sending the same rebuild twice is harmless: a rebuild only
regenerates notes whose source hash changed."""

from __future__ import annotations

import uuid
from typing import Protocol

import structlog

from app.core.config import get_settings

logger = structlog.get_logger(__name__)

REBUILD_TASK = "revision_studio.rebuild_subject"


class RebuildDispatcher(Protocol):
    def available(self) -> bool:
        """False when no broker is configured, so a rebuild could never start."""

    def dispatch(self, user_id: uuid.UUID, subject_id: uuid.UUID) -> bool:
        """Queue a rebuild of one subject. True when the broker accepted it."""


class CeleryRebuildDispatcher:
    def available(self) -> bool:
        return bool(get_settings().celery_broker_url)

    def dispatch(self, user_id: uuid.UUID, subject_id: uuid.UUID) -> bool:
        if not self.available():
            return False
        from app.ingestion.worker import celery_app

        try:
            celery_app.send_task(REBUILD_TASK, args=[str(user_id), str(subject_id)])
        except Exception as exc:  # broker down: topics stay stale
            logger.warning("revision_rebuild_dispatch_failed", error_type=type(exc).__name__)
            return False
        return True


def get_rebuild_dispatcher() -> RebuildDispatcher:
    return CeleryRebuildDispatcher()
