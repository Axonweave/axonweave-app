"""Build a study session for the minutes the learner has: warm-up, practice, new material, wrap-up.

Fixed shares of the time, scaled by the learner's energy; the practice block is filled first with
due cards, then with the revision-plan concepts. Pure standard library."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass


@dataclass(frozen=True)
class Params:
    min_minutes: int = 10
    max_minutes: int = 120
    warmup_share: float = 0.1
    wrapup_share: float = 0.08
    new_share: float = 0.2
    min_block: int = 2  # no block is shorter than this
    seconds_per_card: int = 30
    warmup_cards: int = 3
    min_energy_for_new: float = 0.8  # new material is skipped when the learner is low on energy


@dataclass(frozen=True)
class Step:
    kind: str  # "warmup", "practice", "new" or "wrapup"
    title: str
    minutes: int
    href: str


def compose(
    minutes: int,
    due_cards: int,
    plan_items: Sequence[tuple[str, int]],  # (concept name, minutes), best first
    new_cards: int,
    energy_factor: float = 1.0,
    params: Params | None = None,
) -> list[Step]:
    p = params or Params()
    total = max(p.min_minutes, min(p.max_minutes, round(minutes * min(1.0, energy_factor))))
    warm = max(p.min_block, round(total * p.warmup_share)) if due_cards > 0 else 0
    wrap = max(p.min_block, round(total * p.wrapup_share))
    new = (
        max(p.min_block, round(total * p.new_share))
        if new_cards > 0 and energy_factor >= p.min_energy_for_new
        else 0
    )
    practice = max(0, total - warm - wrap - new)
    steps: list[Step] = []
    if warm:
        n = min(due_cards, p.warmup_cards)
        steps.append(
            Step("warmup", f"Warm up with {n} due card{'' if n == 1 else 's'}", warm, "/revision")
        )
        due_cards -= n
    if practice >= p.min_block:
        parts: list[str] = []
        left = practice
        cards_minutes = min(left, max(0, round(due_cards * p.seconds_per_card / 60)))
        if cards_minutes >= 1 and due_cards > 0:
            parts.append(f"{min(due_cards, cards_minutes * 60 // p.seconds_per_card)} due cards")
            left -= cards_minutes
        for name, mins in plan_items:
            if left < p.min_block:
                break
            parts.append(name)
            left -= min(left, max(p.min_block, mins))
        if parts:  # nothing to practise means no practice block, not an empty one
            title = "Practise: " + ", ".join(parts)
            steps.append(Step("practice", title, practice - max(0, left), "/revision-studio"))
    if new:
        steps.append(Step("new", "Learn something new", new, "/study"))
    steps.append(Step("wrapup", "Wrap up: note what stuck and what to do next", wrap, "/dashboard"))
    return steps
