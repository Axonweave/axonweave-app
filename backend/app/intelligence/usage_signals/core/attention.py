"""Sizes reading and revision pieces to how long the learner stays focused in the app.

A focus span is the time between a `session_start` and the next `session_end`: the browser sends
`session_end` when the tab is hidden and `session_start` when it is visible again, so a span is one
unbroken stretch in the app. Nothing from other apps is ever seen. Pure standard library."""

from __future__ import annotations

import statistics
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class Params:
    min_spans: int = 5  # focus spans needed before the learner's own history is used
    min_span_seconds: int = 60  # shorter spans are accidental tab flicks and are ignored
    max_span_minutes: int = 120  # longer spans are an idle open tab and are ignored
    default_chunk_minutes: int = 15  # used when there is too little history
    min_chunk_minutes: int = 5  # the shortest piece offered
    max_chunk_minutes: int = 40  # the longest piece offered
    chunk_share: float = 0.8  # a piece is this share of the typical focus span, so it ends in time
    break_after_share: float = 1.0  # suggest a break once a stretch reaches this share of the span


@dataclass(frozen=True)
class Mark:
    kind: str
    at: datetime


@dataclass(frozen=True)
class Advice:
    chunk_minutes: int
    break_after_minutes: int
    basis: str  # "history" or "default"
    spans: int  # focus spans behind the answer


def focus_spans(marks: Sequence[Mark], params: Params) -> list[float]:
    """Lengths in seconds of unbroken stretches, oldest first."""
    spans: list[float] = []
    started: datetime | None = None
    for m in sorted(marks, key=lambda m: m.at):
        if m.kind == "session_start":
            started = m.at
        elif m.kind == "session_end" and started is not None:
            seconds = (m.at - started).total_seconds()
            started = None
            if params.min_span_seconds <= seconds <= params.max_span_minutes * 60:
                spans.append(seconds)
    return spans


def advise(marks: Sequence[Mark], params: Params | None = None) -> Advice:
    params = params or Params()
    spans = focus_spans(marks, params)
    if len(spans) < params.min_spans:
        d = params.default_chunk_minutes
        return Advice(d, round(d * params.break_after_share), "default", len(spans))
    typical = statistics.median(spans) / 60
    chunk = max(
        params.min_chunk_minutes, min(params.max_chunk_minutes, round(typical * params.chunk_share))
    )
    return Advice(
        chunk, max(chunk, round(typical * params.break_after_share)), "history", len(spans)
    )
