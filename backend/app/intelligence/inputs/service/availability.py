"""Reads what the configured AI provider declares it can do. No request is made to the provider."""

from __future__ import annotations

from app.ai.orchestration.runtime import AiRuntime
from app.intelligence.inputs.core import handwritten_notes, lecture_audio, screenshot_doubt
from app.intelligence.inputs.core.screenshot_doubt import Availability


def _capabilities(runtime: AiRuntime) -> tuple[dict[str, bool], bool]:
    if not runtime.registry.configured or runtime.registry.provider is None:
        return {}, False
    try:
        return runtime.provider().capabilities.to_dict(), True
    except Exception:  # an unusable provider counts as not available, never as an error
        return {}, False


def screenshot(runtime: AiRuntime) -> Availability:
    caps, configured = _capabilities(runtime)
    return screenshot_doubt.availability(caps, configured)


def handwritten(runtime: AiRuntime) -> Availability:
    caps, configured = _capabilities(runtime)
    return handwritten_notes.availability(caps, configured)


def audio(runtime: AiRuntime) -> Availability:
    caps, configured = _capabilities(runtime)
    return lecture_audio.availability(caps, configured)
