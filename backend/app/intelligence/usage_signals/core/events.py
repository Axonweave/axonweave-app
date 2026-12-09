"""Which events the app can record, which signal each belongs to, and what its meta may hold.

Pure data and rules: no database, no app imports. `answer` and `recall` are recorded by the server
only (the result is known there), so a browser cannot report them."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class KindSpec:
    kind: str
    signal_key: str
    meta: dict[str, str] = field(default_factory=dict)  # key -> "token" or "int"
    from_browser: bool = True


SPECS: tuple[KindSpec, ...] = (
    KindSpec("answer", "learner_lab.results", {"confidence": "token"}, from_browser=False),
    KindSpec("recall", "learner_lab.results", {"confidence": "token"}, from_browser=False),
    KindSpec("hint_request", "learner_lab.hints"),
    KindSpec("revision_open", "usage.page_open"),
    KindSpec("page_open", "usage.page_open", {"page": "token"}),
    KindSpec("feature_open", "usage.page_open", {"feature": "token"}),
    KindSpec("session_start", "usage.session"),
    KindSpec("session_end", "usage.session", {"seconds": "int"}),
    KindSpec("session_abandon", "usage.abandoned", {"seconds": "int"}),
    KindSpec("tutor_message", "usage.tutor_activity", {"chars": "int"}, from_browser=False),
    KindSpec("doubt", "usage.doubt_use", {"style": "token"}),
    KindSpec("enactment_offer", "usage.enactment", from_browser=False),
    KindSpec("repair", "usage.repair", {"style": "token"}, from_browser=False),
    KindSpec("doubted_passage", "usage.doubted_passages", from_browser=False),
    KindSpec("energy_checkin", "usage.energy", {"level": "int"}, from_browser=False),
    KindSpec("hint_level", "learner_lab.hints", {"level": "int"}, from_browser=False),
    KindSpec("restraint_decision", "learner_lab.hints", {"decision": "token"}, from_browser=False),
    KindSpec("teach_back", "learner_lab.results", {"score": "int"}, from_browser=False),
    KindSpec("study_mode", "usage.study_mode", {"mode": "token"}),
)
BY_KIND: dict[str, KindSpec] = {s.kind: s for s in SPECS}


def spec_for(kind: str) -> KindSpec | None:
    return BY_KIND.get(kind)


def browser_kinds() -> frozenset[str]:
    return frozenset(s.kind for s in SPECS if s.from_browser)


# Kinds the first eight ideas already recorded under the `learner_lab.event_log` flag. Every other
# kind needs the `usage_signals.events` flag.
LAB_KINDS: frozenset[str] = frozenset(
    {
        "answer",
        "recall",
        "hint_request",
        "session_start",
        "session_end",
        "revision_open",
        "doubt",
    }
)
