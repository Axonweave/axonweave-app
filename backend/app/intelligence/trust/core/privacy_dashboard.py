"""Pure summary behind the privacy dashboard: one row per signal with its switch and how much has
been recorded under it. No database, no app imports."""

from __future__ import annotations

from collections.abc import Collection, Mapping
from dataclasses import dataclass


@dataclass(frozen=True)
class SignalRow:
    key: str
    description: str
    on: bool
    recorded: int


def summarise(
    signals: Collection[tuple[str, str, tuple[str, ...]]],
    counts_by_kind: Mapping[str, int],
    switched_off: Collection[str],
) -> list[SignalRow]:
    """`signals` holds (key, description, kinds). A signal's count is the sum over its kinds."""
    off = set(switched_off)
    return [
        SignalRow(key, description, key not in off, sum(counts_by_kind.get(k, 0) for k in kinds))
        for key, description, kinds in sorted(signals)
    ]
