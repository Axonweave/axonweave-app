"""Screenshot to doubt: whether an image can be sent to the AI provider in use. Pure.

The provider layer declares what a model supports (`Capabilities`). Until a provider declares image
input, this feature is "not available" and nothing about an image is read, sent or stored."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass

CAPABILITY = "image_input"


@dataclass(frozen=True)
class Availability:
    available: bool
    reason: str | None  # why not, in words for the learner


def availability(capabilities: Mapping[str, bool] | None, configured: bool) -> Availability:
    if not configured:
        return Availability(False, "No AI provider is set up.")
    if not (capabilities or {}).get(CAPABILITY, False):
        return Availability(False, "The AI provider in use cannot read images yet.")
    return Availability(True, None)
