"""Lecture audio to notes and a map: whether the provider accepts audio. Pure.

Needs a provider that declares audio input; otherwise the feature says it is not available and no
audio is read, sent or stored."""

from __future__ import annotations

from collections.abc import Mapping

from app.intelligence.inputs.core.screenshot_doubt import Availability

CAPABILITY = "audio_input"


def availability(capabilities: Mapping[str, bool] | None, configured: bool) -> Availability:
    if not configured:
        return Availability(False, "No AI provider is set up.")
    if not (capabilities or {}).get(CAPABILITY, False):
        return Availability(False, "The AI provider in use cannot listen to recordings yet.")
    return Availability(True, None)
