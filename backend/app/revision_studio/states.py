"""The one place that maps mastery states to the four Revision Studio colours (D-152)."""

from __future__ import annotations

from collections.abc import Iterable

REMEMBERED = "remembered"
SHAKY = "shaky"
FORGOTTEN = "forgotten"
NOT_TESTED = "not_tested"
NOTE_STATES = (REMEMBERED, SHAKY, FORGOTTEN, NOT_TESTED)
NEEDS_REVIEW = frozenset({SHAKY, FORGOTTEN})

_MAP = {
    "STRONG": REMEMBERED,
    "PROFICIENT": REMEMBERED,
    "DEVELOPING": SHAKY,
    "LEARNING": FORGOTTEN,
    "NOT_ASSESSED": NOT_TESTED,
    "INSUFFICIENT_EVIDENCE": NOT_TESTED,
}


def note_state(mastery_state: str | None) -> str:
    """A concept without a stored state has no evidence, so it is not tested (never weak)."""
    return _MAP.get(mastery_state or "NOT_ASSESSED", NOT_TESTED)


def summarise(states: Iterable[str], estimates: Iterable[float | None]) -> dict[str, object]:
    """Counts per Studio state, the average mastery estimate (None when nothing was assessed) and
    how many notes need review."""
    counts = dict.fromkeys(NOTE_STATES, 0)
    for state in states:
        counts[state] += 1
    values = [e for e in estimates if e is not None]
    return {
        "counts": counts,
        "average": round(sum(values) / len(values), 3) if values else None,
        "needs_review": counts[SHAKY] + counts[FORGOTTEN],
    }
