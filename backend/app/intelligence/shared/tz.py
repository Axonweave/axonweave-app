"""Timezone helper shared by the intelligence services."""

from __future__ import annotations

from datetime import datetime
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError


def offset_minutes(timezone: str, now: datetime) -> int:
    """The learner's offset from UTC in minutes at `now`; 0 for an unknown zone name."""
    try:
        off = ZoneInfo(timezone).utcoffset(now)
    except (ZoneInfoNotFoundError, ValueError):
        return 0
    return int(off.total_seconds() // 60) if off else 0
