"""The signal registry: every behaviour the app records about a learner is declared here.

A signal has a key, a plain-language description and a default. The privacy dashboard lists
them and lets the learner switch each one off; a switched-off signal records nothing. Each
recorded event kind belongs to exactly one signal. Modules register their signals at import
time (see each module's `signals.py`); nothing is recorded under an unregistered kind."""

from __future__ import annotations

import uuid
from collections.abc import Awaitable, Callable
from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession


@dataclass(frozen=True)
class Signal:
    key: str  # <module>.<name>
    description: str  # shown to the learner, in plain words
    module: str
    default_on: bool = True


_SIGNALS: dict[str, Signal] = {}
_KIND_SIGNAL: dict[str, str] = {}


def register_signal(signal: Signal) -> Signal:
    _SIGNALS.setdefault(signal.key, signal)
    return _SIGNALS[signal.key]


def register_kind(kind: str, signal_key: str) -> None:
    """Attach an event kind to a registered signal."""
    if signal_key not in _SIGNALS:
        raise ValueError(f"unknown signal {signal_key}")
    _KIND_SIGNAL[kind] = signal_key


def all_signals() -> list[Signal]:
    return sorted(_SIGNALS.values(), key=lambda s: s.key)


def signal_for_kind(kind: str) -> str | None:
    return _KIND_SIGNAL.get(kind)


def known_kinds() -> frozenset[str]:
    return frozenset(_KIND_SIGNAL)


def kinds_for_signal(signal_key: str) -> list[str]:
    return sorted(k for k, key in _KIND_SIGNAL.items() if key == signal_key)


# Modules that keep rows outside the event table register a cleaner so "delete this signal's data"
# in the privacy dashboard removes those rows too. A cleaner returns how many rows it deleted.
Cleaner = Callable[[AsyncSession, uuid.UUID], Awaitable[int]]
_CLEANERS: dict[str, Cleaner] = {}


def register_cleaner(signal_key: str, cleaner: Cleaner) -> None:
    _CLEANERS[signal_key] = cleaner


def cleaner_for(signal_key: str) -> Cleaner | None:
    return _CLEANERS.get(signal_key)
