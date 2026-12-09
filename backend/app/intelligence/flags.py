"""Feature flags for the intelligence modules. Flags live in `flags.json`, never in `.env`.

Entry shape: {"enabled": false, "description": "", "risk": "", "requires": [],
"rollout_percent": 100, "allow_users": []}. Key format is `<module>.<feature>`.

A flag is on for a learner only when all of these hold:
  1. it is `enabled` in `flags.json`, or overridden to enabled in `flags.local.json` (a git-ignored
     file for a dev machine; its entries are merged over the file's entry key by key);
  2. every flag listed in `requires` is on for that learner;
  3. the learner is in `allow_users`, or their stable hash bucket (0 to 99) is below
     `rollout_percent`.
An unknown key is off. With no user id, only a flag at 100 percent can be on.

`require_flag(key)` is a FastAPI dependency that answers 404 while the flag is off, so the
feature looks absent. Consent is separate: a flag says the feature exists, consent
says this learner is tracked (see `shared/consent.py`).
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

from fastapi import HTTPException

from app.core.dependencies import ActiveUser

_DIR = Path(__file__).resolve().parent
FLAGS_FILE = _DIR / "flags.json"
LOCAL_FILE = _DIR / "flags.local.json"

DEFAULT_ENTRY: dict[str, Any] = {
    "enabled": False,
    "description": "",
    "risk": "",
    "requires": [],
    "rollout_percent": 100,
    "allow_users": [],
}

_cache: dict[str, tuple[float, dict[str, Any]]] = {}
_overrides: dict[str, bool] = {}  # set by tests and tools through `override_flags`


def _read(path: Path) -> dict[str, Any]:
    """The JSON object in `path`, cached by modification time. Missing or broken files are empty."""
    try:
        stamp = path.stat().st_mtime
    except OSError:
        return {}
    hit = _cache.get(str(path))
    if hit is not None and hit[0] == stamp:
        return hit[1]
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        data = {}
    clean = data if isinstance(data, dict) else {}
    _cache[str(path)] = (stamp, clean)
    return clean


def all_flags() -> dict[str, dict[str, Any]]:
    """Every declared flag with the local overrides merged in."""
    base = _read(FLAGS_FILE)
    local = _read(LOCAL_FILE)
    merged: dict[str, dict[str, Any]] = {}
    for key in {*base, *local}:
        entry = dict(DEFAULT_ENTRY)
        for source in (base.get(key), local.get(key)):
            if isinstance(source, dict):
                entry.update(source)
        merged[key] = entry
    return merged


def _bucket(key: str, user_id: str) -> int:
    digest = hashlib.sha256(f"{key}:{user_id}".encode()).digest()
    return int.from_bytes(digest[:4], "big") % 100


def _on(
    key: str, user_id: str | None, flags: dict[str, dict[str, Any]], seen: frozenset[str]
) -> bool:
    if key in seen:  # a requires-cycle can never be satisfied
        return False
    if key in _overrides:
        return _overrides[key]
    entry = flags.get(key)
    if entry is None or entry.get("enabled") is not True:
        return False
    if not all(_on(r, user_id, flags, seen | {key}) for r in entry.get("requires", [])):
        return False
    if user_id is not None and user_id in entry.get("allow_users", []):
        return True
    percent = int(entry.get("rollout_percent", 100))
    if percent >= 100:
        return True
    return user_id is not None and _bucket(key, user_id) < percent


def is_enabled(key: str, user_id: str | None = None) -> bool:
    return _on(key, user_id, all_flags(), frozenset())


def enabled_keys(user_id: str | None) -> list[str]:
    """The flags that are on for this learner, sorted."""
    flags = all_flags()
    keys = {*flags, *_overrides}
    return sorted(k for k in keys if _on(k, user_id, flags, frozenset()))


@contextmanager
def override_flags(values: dict[str, bool]) -> Iterator[None]:
    """Force flags on or off inside the block (tests and dev tools). Not read from any file."""
    before = dict(_overrides)
    _overrides.update(values)
    try:
        yield
    finally:
        _overrides.clear()
        _overrides.update(before)


def set_override(key: str, value: bool | None) -> None:
    """Set or clear one forced flag value; used by the test fixture."""
    if value is None:
        _overrides.pop(key, None)
    else:
        _overrides[key] = value


def require_flag(key: str) -> Callable[..., Any]:
    """A FastAPI dependency: 404 while the flag is off for the caller."""

    async def dependency(user: ActiveUser) -> None:
        if not is_enabled(key, str(user.id)):
            raise HTTPException(
                status_code=404, detail={"code": "RESOURCE_NOT_FOUND", "message": "Not found."}
            )

    return dependency
