"""Manifest of the tutor_policy module."""

from app.intelligence.shared.manifest import Manifest

MANIFEST = Manifest(
    name="tutor_policy",
    version="1.0.0",
    flags=(
        "tutor_policy.try_first",
        "tutor_policy.hint_ladder",
        "tutor_policy.frustration",
        "tutor_policy.explanation_style",
        "tutor_policy.restraint_gate",
        "tutor_policy.reading_level",
        "tutor_policy.language_mix",
        "tutor_policy.aware_retrieval",
        "tutor_policy.doubt_followup",
        "tutor_policy.doubt_to_card",
        "tutor_policy.teach_back",
    ),
)
