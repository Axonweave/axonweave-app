"""The privacy dashboard: what is recorded, per-signal switches, and per-signal delete."""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.intelligence.learner_lab.service.errors import LearnerEventTargetNotFoundError
from app.intelligence.shared.consent import get_consent
from app.intelligence.shared.signals import all_signals, cleaner_for, kinds_for_signal
from app.intelligence.trust.core.privacy_dashboard import summarise
from app.intelligence.trust.data.repository import PrivacyRepository
from app.intelligence.usage_signals import signals as _registry  # noqa: F401  (fills the registry)


def _known(key: str) -> bool:
    return any(s.key == key for s in all_signals())


async def dashboard(db: AsyncSession, user_id: uuid.UUID) -> dict[str, Any]:
    consent = await get_consent(db, user_id)
    counts = await PrivacyRepository(db).counts_by_kind(user_id)
    rows = summarise(
        [(s.key, s.description, tuple(kinds_for_signal(s.key))) for s in all_signals()],
        counts,
        consent.signals_off,
    )
    return {
        "tracking_enabled": consent.tracking,
        "total_recorded": sum(counts.values()),
        "signals": [r.__dict__ for r in rows],
    }


async def set_signal(db: AsyncSession, user_id: uuid.UUID, key: str, on: bool) -> dict[str, Any]:
    if not _known(key):
        raise LearnerEventTargetNotFoundError
    consent = await get_consent(db, user_id)
    off = set(consent.signals_off)
    off.discard(key) if on else off.add(key)
    await PrivacyRepository(db).set_signals_off(user_id, sorted(off))
    await db.commit()
    return await dashboard(db, user_id)


async def delete_signal_data(db: AsyncSession, user_id: uuid.UUID, key: str) -> int:
    if not _known(key):
        raise LearnerEventTargetNotFoundError
    deleted = await PrivacyRepository(db).delete_kinds(user_id, kinds_for_signal(key))
    cleaner = cleaner_for(key)
    if cleaner is not None:
        deleted += await cleaner(db, user_id)
    await db.commit()
    return deleted
