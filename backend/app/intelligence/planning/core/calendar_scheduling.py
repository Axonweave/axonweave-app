"""Fit study sessions into free time read from an .ics file. Pure standard library.

Only busy/free blocks are kept: titles, places and attendees in the file are never read. Free slots
are scored by how much of them falls inside the learner's usual study window. Recurring events are
not expanded (counted and reported instead). "now" and the time zone are passed in."""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

DT = re.compile(r"^(\d{8})(?:T(\d{6})(Z)?)?$")


@dataclass(frozen=True)
class Params:
    horizon_days: int = 14  # days ahead of today that are kept
    max_blocks: int = 500
    max_chars: int = 300_000
    default_event_minutes: int = 60  # when an event has no end
    day_start_hour: int = 8  # slots are never offered before this local hour
    day_end_hour: int = 22  # ...or after this one
    default_window: tuple[int, int] = (9, 21)  # the study window when the learner set none
    min_slot_minutes: int = 20
    max_slots: int = 8


@dataclass(frozen=True)
class Parsed:
    busy: tuple[tuple[datetime, datetime], ...]  # UTC, merged, sorted
    ignored_recurring: int
    ignored_all_day: int


@dataclass(frozen=True)
class Slot:
    start: datetime  # UTC
    end: datetime
    score: float  # 0..1: how much of it is inside the learner's usual window


def _unfold(text: str) -> list[str]:
    lines: list[str] = []
    for raw in text.replace("\r\n", "\n").replace("\r", "\n").split("\n"):
        if raw[:1] in (" ", "\t") and lines:
            lines[-1] += raw[1:]
        else:
            lines.append(raw)
    return lines


def _when(name_params: str, value: str, zone: ZoneInfo) -> tuple[datetime | None, bool]:
    """(UTC datetime, is_all_day). None when the value cannot be read."""
    m = DT.match(value.strip())
    if not m:
        return None, False
    g = m.group(1)
    try:
        d = date(int(g[:4]), int(g[4:6]), int(g[6:8]))
    except ValueError:
        return None, False
    if m.group(2) is None:
        return None, True
    h = m.group(2)
    try:
        t = time(int(h[:2]), int(h[2:4]), int(h[4:6]))
    except ValueError:
        return None, False
    if m.group(3):
        return datetime.combine(d, t, tzinfo=UTC), False
    tz = zone
    tzid = re.search(r"TZID=([^;:]+)", name_params)
    if tzid:
        try:
            tz = ZoneInfo(tzid.group(1))
        except (ZoneInfoNotFoundError, ValueError):
            tz = zone
    return datetime.combine(d, t, tzinfo=tz).astimezone(UTC), False


def parse_ics(text: str, zone: ZoneInfo, now: datetime, params: Params | None = None) -> Parsed:
    p = params or Params()
    lo, hi = now - timedelta(days=1), now + timedelta(days=p.horizon_days)
    spans: list[tuple[datetime, datetime]] = []
    recurring = all_day = 0
    event: dict[str, str] | None = None
    for line in _unfold(text[: p.max_chars]):
        up = line.upper()
        if up == "BEGIN:VEVENT":
            event = {}
        elif up == "END:VEVENT" and event is not None:
            ev, event = event, None
            if "RRULE" in ev:
                recurring += 1
                continue
            start, start_all = _when(ev.get("DTSTART_P", ""), ev.get("DTSTART", ""), zone)
            if start_all:
                all_day += 1
                continue
            if start is None:
                continue
            end, _ = _when(ev.get("DTEND_P", ""), ev.get("DTEND", ""), zone)
            if end is None or end <= start:
                end = start + timedelta(minutes=p.default_event_minutes)
            if end > lo and start < hi:
                spans.append((max(start, lo), min(end, hi)))
        elif event is not None and ":" in line:
            name, _, value = line.partition(":")
            key = name.split(";")[0].upper()
            if key in ("DTSTART", "DTEND"):
                event[key] = value
                event[key + "_P"] = name
            elif key == "RRULE":
                event["RRULE"] = "1"
    return Parsed(tuple(_merge(spans)[: p.max_blocks]), recurring, all_day)


def _merge(spans: list[tuple[datetime, datetime]]) -> list[tuple[datetime, datetime]]:
    out: list[tuple[datetime, datetime]] = []
    for s, e in sorted(spans):
        if out and s <= out[-1][1]:
            out[-1] = (out[-1][0], max(out[-1][1], e))
        else:
            out.append((s, e))
    return out


def _window_overlap(
    start: datetime, end: datetime, zone: ZoneInfo, window: tuple[int, int]
) -> float:
    total = (end - start).total_seconds()
    if total <= 0:
        return 0.0
    w0, w1 = window
    inside = 0.0
    day = start.astimezone(zone).date() - timedelta(days=1)
    for _ in range(3):
        a = datetime.combine(day, time(w0), tzinfo=zone).astimezone(UTC)
        b = datetime.combine(day, time(w1 % 24), tzinfo=zone).astimezone(UTC)
        if w1 <= w0:
            b += timedelta(days=1)
        inside += max(0.0, (min(end, b) - max(start, a)).total_seconds())
        day += timedelta(days=1)
    return min(1.0, inside / total)


def free_slots(
    busy: list[tuple[datetime, datetime]],
    zone: ZoneInfo,
    now: datetime,
    session_minutes: int,
    window: tuple[int, int] | None = None,
    params: Params | None = None,
) -> list[Slot]:
    p = params or Params()
    win = window or p.default_window
    need = timedelta(minutes=max(session_minutes, p.min_slot_minutes))
    today: date = now.astimezone(zone).date()
    slots: list[Slot] = []
    for d in range(7):
        day = today + timedelta(days=d)
        a = datetime.combine(day, time(p.day_start_hour), tzinfo=zone).astimezone(UTC)
        b = datetime.combine(day, time(p.day_end_hour), tzinfo=zone).astimezone(UTC)
        cursor = max(a, now)
        for s, e in [x for x in busy if x[1] > cursor and x[0] < b]:
            if s - cursor >= need:
                slots.append(Slot(cursor, s, 0.0))
            cursor = max(cursor, e)
        if b - cursor >= need:
            slots.append(Slot(cursor, b, 0.0))
    scored: list[Slot] = []
    step = timedelta(minutes=30)
    for w in slots:
        best: Slot | None = None
        start = w.start
        while start + need <= w.end:
            cand = Slot(start, start + need, _window_overlap(start, start + need, zone, win))
            if best is None or cand.score > best.score:
                best = cand
            start += step
        if best is not None:
            scored.append(best)
    scored.sort(key=lambda s: (-s.score, s.start))
    return scored[: p.max_slots]
