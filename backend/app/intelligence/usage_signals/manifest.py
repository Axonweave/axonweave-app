"""Manifest of the usage_signals module."""

from app.intelligence.shared.manifest import Manifest

MANIFEST = Manifest(
    name="usage_signals",
    version="1.0.0",
    flags=(
        "usage_signals.events",
        "usage_signals.response_time",
        "usage_signals.enactment_gap",
        "usage_signals.attention_chunking",
        "usage_signals.repair_signal",
        "usage_signals.doubted_passages",
    ),
)
