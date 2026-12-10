"""Manifest of the practice module."""

from app.intelligence.shared.manifest import Manifest

MANIFEST = Manifest(
    name="practice",
    version="1.0.0",
    flags=(
        "practice.personal_review_timing",
        "practice.fading",
        "practice.interleaving",
        "practice.sleep_spacing",
        "practice.thinking_ratio",
        "practice.streak_recovery",
        "practice.effort_rewards",
        "practice.adaptive_quiz",
        "practice.rewrite_forgotten",
        "practice.spot_mistake",
        "practice.recall_feed",
        "practice.pressure_rehearsal",
        "practice.format_bandit",
        "practice.voice_viva",
    ),
)
