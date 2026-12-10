"""Handwritten notes to text and concepts: whether the provider can read a photo. Pure.

Same rule as the other image input: needs a provider that declares image input; otherwise the
feature says it is not available and no photo is read, sent or stored."""

from __future__ import annotations

from collections.abc import Mapping

from app.intelligence.inputs.core.screenshot_doubt import CAPABILITY, Availability


def availability(capabilities: Mapping[str, bool] | None, configured: bool) -> Availability:
    if not configured:
        return Availability(False, "No AI provider is set up.")
    if not (capabilities or {}).get(CAPABILITY, False):
        return Availability(False, "The AI provider in use cannot read photos yet.")
    return Availability(True, None)
