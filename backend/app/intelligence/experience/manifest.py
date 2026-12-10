"""Manifest of the experience module."""

from app.intelligence.shared.manifest import Manifest

MANIFEST = Manifest(
    name="experience",
    version="1.0.0",
    flags=(
        "experience.today_screen",
        "experience.welcome_card",
        "experience.session_composer",
        "experience.warmup",
        "experience.session_wrapup",
        "experience.win_moments",
        "experience.gentle_return",
        "experience.weekly_report",
    ),
)
