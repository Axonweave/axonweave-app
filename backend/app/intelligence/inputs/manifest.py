"""Manifest of the inputs module."""

from app.intelligence.shared.manifest import Manifest

MANIFEST = Manifest(
    name="inputs",
    version="1.0.0",
    flags=(
        "inputs.screenshot_doubt",
        "inputs.handwritten_notes",
        "inputs.lecture_audio",
    ),
)
