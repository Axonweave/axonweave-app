"""The explain-why helper every suggestion uses: `explain(kind, inputs)` gives one plain sentence.
The templates live in the trust module's core; this is the shared entry point."""

from app.intelligence.flags import is_enabled
from app.intelligence.trust.core.explain_why import explain

EXPLAIN_FLAG = "trust.explain_why"


def why_for(user_id: str, kind: str, inputs: dict[str, object]) -> str | None:
    """The reason line, or None while the `trust.explain_why` flag is off for this learner."""
    return explain(kind, inputs) if is_enabled(EXPLAIN_FLAG, user_id) else None


__all__ = ["explain", "why_for"]
