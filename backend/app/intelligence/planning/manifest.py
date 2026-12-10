"""Manifest of the planning module."""

from app.intelligence.shared.manifest import Manifest

MANIFEST = Manifest(
    name="planning",
    version="1.0.0",
    flags=(
        "planning.readiness_forecast",
        "planning.exam_week_mode",
        "planning.multi_subject",
        "planning.calendar",
    ),
)
