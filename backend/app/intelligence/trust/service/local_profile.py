"""Local-first profile: the switch, and the daily counts a device sends. Off by default."""

from __future__ import annotations

import uuid
from datetime import date
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.intelligence.shared.clock import now_utc
from app.intelligence.trust.core.local_profile import clean
from app.intelligence.trust.data.local_profile import LocalProfileRepository
from app.intelligence.trust.service.errors import ExperimentInvalidError

SHOWN_DAYS = 60


async def view(db: AsyncSession, user_id: uuid.UUID) -> dict[str, Any]:
    repo = LocalProfileRepository(db)
    return {
        "enabled": await repo.enabled(user_id),
        "days": [{"day": d, "events": n} for d, n in await repo.days(user_id, SHOWN_DAYS)],
    }


async def set_enabled(db: AsyncSession, user_id: uuid.UUID, on: bool) -> dict[str, Any]:
    await LocalProfileRepository(db).set_enabled(user_id, on)
    await db.commit()
    return await view(db, user_id)


async def send_days(
    db: AsyncSession, user_id: uuid.UUID, rows: list[tuple[date, int]]
) -> dict[str, Any]:
    repo = LocalProfileRepository(db)
    if not await repo.enabled(user_id):
        raise ExperimentInvalidError  # nothing is accepted unless the learner switched it on
    days = clean(rows, now_utc().date())
    if days is None:
        raise ExperimentInvalidError
    await repo.upsert(user_id, days)
    await db.commit()
    return await view(db, user_id)


async def delete_days(db: AsyncSession, user_id: uuid.UUID) -> int:
    n = await LocalProfileRepository(db).delete_all(user_id)
    await db.commit()
    return n
