"""Manifest of the learner_model module."""

from app.intelligence.shared.manifest import Manifest

MANIFEST = Manifest(
    name="learner_model",
    version="1.0.0",
    flags=(
        "learner_model.onboarding",
        "learner_model.calibration",
        "learner_model.hidden_strength",
        "learner_model.concept_forgetting",
        "learner_model.interference",
        "learner_model.misconceptions",
        "learner_model.insight_cards",
        "learner_model.energy_checkin",
    ),
)
