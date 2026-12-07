"""Runs every Learner Lab module's `simulate()` and prints a short table.

Usage, from backend/:  python -m app.learner_lab.sim.run_all
A module that does not exist yet, or has no `simulate()`, is skipped; nothing here can fail the run.
"""

from __future__ import annotations

import importlib
import importlib.util
from collections.abc import Callable
from typing import Any

# (module name, idea id) in build order
MODULES: tuple[tuple[str, str], ...] = (
    ("event_profile", "I-01"),
    ("mastery_rb2", "I-02"),
    ("diagnosis", "I-03"),
    ("elo", "I-15"),
    ("try_first", "I-21"),
    ("revision_budget", "I-31"),
    ("nudges", "I-33"),
    ("edge_confidence", "I-40"),
)
PACKAGE = "app.learner_lab"


def _load(name: str) -> Callable[[], Any] | None:
    """The module's simulate function, or None when the module or the function is missing."""
    if importlib.util.find_spec(f"{PACKAGE}.{name}") is None:
        return None
    module = importlib.import_module(f"{PACKAGE}.{name}")
    simulate = getattr(module, "simulate", None)
    return simulate if callable(simulate) else None


def main() -> int:
    rows: list[tuple[str, str, str]] = []
    for name, idea in MODULES:
        simulate = _load(name)
        if simulate is None:
            continue
        try:
            result = simulate()
            rows.append((idea, name, "ok" if result is None else str(result)))
        except Exception as exc:  # report it, keep running the others
            rows.append((idea, name, f"failed: {type(exc).__name__}"))

    if not rows:
        print("no modules yet")
        return 0
    width = max(len(r[1]) for r in rows)
    print(f"{'idea':<6} {'module':<{width}}  result")
    for idea, name, result in rows:
        print(f"{idea:<6} {name:<{width}}  {result}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
