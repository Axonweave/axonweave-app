"""Quiet study rooms: presence rules. Pure standard library.

A room is an invite link. Members only ever see how many people are studying right now, never who.
Someone counts as present while they have sent a heartbeat recently. No chat, no names."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta


@dataclass(frozen=True)
class Params:
    present_seconds: int = 120  # a heartbeat this recent counts as studying
    max_members: int = 12
    max_rooms_owned: int = 5
    name_max: int = 60


def clean_name(raw: str | None, params: Params | None = None) -> str:
    p = params or Params()
    text = " ".join((raw or "").split())[: p.name_max]
    return text or "Study room"


def present_count(
    last_seen: Sequence[datetime | None], now: datetime, params: Params | None = None
) -> int:
    p = params or Params()
    since = now - timedelta(seconds=p.present_seconds)
    return sum(1 for t in last_seen if t is not None and t >= since)
