"""Privacy helpers: nothing free-form ever reaches an event or signal table.

`clean_meta` keeps only the keys a kind allows, as short lowercase tokens or bounded whole numbers.
Anything else (long text, other keys, odd characters) makes the whole value invalid, so a learner's
words cannot slip into stored behaviour data."""

from __future__ import annotations

import re
from collections.abc import Mapping
from typing import Any

TOKEN = re.compile(r"^[a-z0-9_.:-]{1,40}$")
MAX_INT = 1_000_000


def clean_meta(allowed: Mapping[str, str], meta: Mapping[str, Any] | None) -> dict[str, Any] | None:
    """`allowed` maps a key to "token" or "int". Returns the cleaned dict, `{}` for no meta, or
    None when anything is not allowed."""
    if not meta:
        return {}
    out: dict[str, Any] = {}
    for key, value in meta.items():
        kind = allowed.get(key)
        if kind == "token" and isinstance(value, str) and TOKEN.match(value):
            out[key] = value
        elif (
            kind == "int"
            and isinstance(value, int)
            and not isinstance(value, bool)
            and 0 <= value <= MAX_INT
        ):
            out[key] = value
        else:
            return None
    return out
