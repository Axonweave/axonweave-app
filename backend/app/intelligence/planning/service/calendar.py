"""Upload an .ics file, keep only busy blocks, and suggest study slots in the free time."""

from __future__ import annotations

from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.localtime import user_zone
from app.intelligence.planning.core.calendar_scheduling import Params, free_slots, parse_ics
from app.intelligence.planning.data.repository import PlanningRepository
from app.intelligence.planning.service.errors import CalendarInvalidError
from app.intelligence.shared.clock import now_utc
from app.models.user import User


async def upload(db: AsyncSession, user: User, ics: str) -> dict[str, Any]:
    p = Params()
    if "BEGIN:VCALENDAR" not in ics.upper() or len(ics) > p.max_chars:
        raise CalendarInvalidError
    parsed = parse_ics(ics, user_zone(user), now_utc(), p)
    await PlanningRepository(db).replace_blocks(user.id, list(parsed.busy))
    await db.commit()  # the file text itself is dropped here; only the blocks remain
    return {
        "blocks": len(parsed.busy),
        "ignored_recurring": parsed.ignored_recurring,
        "ignored_all_day": parsed.ignored_all_day,
    }


async def clear(db: AsyncSession, user: User) -> None:
    await PlanningRepository(db).clear_blocks(user.id)
    await db.commit()


async def slots(db: AsyncSession, user: User, minutes: int) -> dict[str, Any]:
    now = now_utc()
    repo = PlanningRepository(db)
    busy = await repo.blocks(user.id, now)
    found = free_slots(busy, user_zone(user), now, minutes, await repo.window(user.id))
    return {
        "has_calendar": bool(busy),
        "slots": [
            {"starts_at": s.start, "ends_at": s.end, "fit": round(s.score, 2)} for s in found
        ],
    }
