"""Rank candidate actions for the Today screen by value per minute. Pure standard library.

Each candidate carries a value (how much it helps, on a rough common scale), the minutes it takes
and a plain reason from the explain-why helper. The three best by value per minute are shown, with
their time. Ties break by a fixed kind order, so the screen is stable between loads."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass


@dataclass(frozen=True)
class Params:
    top: int = 3
    due_cap: int = 20  # due cards counted per session
    seconds_per_card: int = 30
    value_per_due_card: float = 0.12
    exam_base: float = 2.0
    exam_urgency_days: float = 14.0  # exam value grows as the exam nears
    weak_scale: float = 3.0  # value of a concept the learner would not recall at all
    resume_value: float = 1.0
    resume_minutes: int = 10
    insight_value: float = 0.5
    insight_minutes: int = 1
    kind_order: tuple[str, ...] = ("exam", "due", "weak", "resume", "insight")


@dataclass(frozen=True)
class Action:
    kind: str  # "due", "weak", "exam", "resume" or "insight"
    title: str
    href: str
    minutes: int
    value: float
    why: str | None


def due_action(count: int, exam_days: int | None, p: Params) -> tuple[int, float]:
    """(minutes, value) of working through today's due cards."""
    n = min(count, p.due_cap)
    minutes = max(2, round(n * p.seconds_per_card / 60))
    value = n * p.value_per_due_card
    if exam_days is not None and exam_days <= p.exam_urgency_days:
        value *= 1.0 + (p.exam_urgency_days - exam_days) / p.exam_urgency_days
    return minutes, value


def exam_value(days_left: int, p: Params) -> float:
    return p.exam_base + min(3.0, p.exam_urgency_days / max(1, days_left))


def weak_value(predicted_recall: float, p: Params) -> float:
    return (1.0 - max(0.0, min(1.0, predicted_recall))) * p.weak_scale


def rank(actions: Sequence[Action], params: Params | None = None) -> list[Action]:
    p = params or Params()
    order = {k: i for i, k in enumerate(p.kind_order)}
    ranked = sorted(
        (a for a in actions if a.minutes > 0 and a.value > 0),
        key=lambda a: (-(a.value / a.minutes), order.get(a.kind, 99), a.title),
    )
    return ranked[: p.top]
