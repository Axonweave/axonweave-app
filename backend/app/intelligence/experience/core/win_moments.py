"""Win moments: a quiet message when a real milestone happens. Pure standard library.

Milestones, never time spent: a concept first reaches "strong" mastery, or a concept that was weak
is now solid. The first time the feature looks at a learner everything is recorded silently as a
baseline, so old progress is not celebrated all at once. At most one message per day."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass


@dataclass(frozen=True)
class Params:
    weak_below: float = 0.4
    strong_from: float = 0.8
    recovered_from: float = 0.6  # a weak concept at or above this has recovered


@dataclass(frozen=True)
class Row:
    concept_id: str
    kind: str  # "weak", "strong" or "recovered"
    shown: bool  # recorded with a message (False for silent baseline rows)


@dataclass(frozen=True)
class Outcome:
    rows: tuple[Row, ...]  # new rows to store
    win_concept: str | None
    win_kind: str | None  # "strong" or "recovered"


def detect(
    mastery: Mapping[str, float],
    known: Mapping[str, set[str]],
    first_look: bool,
    shown_today: bool,
    params: Params | None = None,
) -> Outcome:
    p = params or Params()
    rows: list[Row] = []
    wins: list[tuple[float, str, str]] = []
    for cid in sorted(mastery):
        m = mastery[cid]
        have = known.get(cid, set())
        if m < p.weak_below and "weak" not in have:
            rows.append(Row(cid, "weak", False))
        if m >= p.strong_from and "strong" not in have:
            kind = "recovered" if "weak" in have and "recovered" not in have else "strong"
            if first_look or shown_today:
                rows.append(Row(cid, "strong", False))
            else:
                wins.append((m, cid, kind))
        elif m >= p.recovered_from and "weak" in have and "recovered" not in have:
            if first_look or shown_today:
                rows.append(Row(cid, "recovered", False))
            else:
                wins.append((m, cid, "recovered"))
    if not wins:
        return Outcome(tuple(rows), None, None)
    wins.sort(key=lambda w: (w[2] != "recovered", -w[0], w[1]))  # a recovery first
    _, cid, kind = wins[0]
    rows.append(Row(cid, "strong" if kind == "strong" else "recovered", True))
    if kind == "recovered" and mastery[cid] >= p.strong_from:
        rows.append(Row(cid, "strong", False))
    return Outcome(tuple(rows), cid, kind)


def message(kind: str, name: str) -> str:
    if kind == "recovered":
        return f"You turned {name} around. It was hard before and it is solid now."
    return f"{name} is now a strong topic for you."


def names_needed(outcome: Outcome) -> Sequence[str]:
    return [outcome.win_concept] if outcome.win_concept else []
