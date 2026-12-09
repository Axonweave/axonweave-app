"""One place to read the current time, so nothing else calls `datetime.now()` for intelligence
logic. Pure algorithms take `now` as an argument; services call `now_utc()` and pass it down."""

from datetime import UTC, datetime


def now_utc() -> datetime:
    return datetime.now(UTC)
