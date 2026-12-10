"""Manifest of the learner_lab module: eight built ideas, each behind its own flag.

core/ holds the pure algorithms (one file per idea), sim/ the seeded simulations, data/ the event
table and repository, service/ the code that joins them, api/ the routes and schemas."""

from app.intelligence.shared.manifest import Manifest

MANIFEST = Manifest(
    name="learner_lab",
    version="1.0.0",
    flags=(
        "learner_lab.event_log",
        "learner_lab.shadow_mastery",
        "learner_lab.diagnosis",
        "learner_lab.elo_ratings",
        "learner_lab.hint_policy",
        "learner_lab.revision_plan",
        "learner_lab.nudge_preview",
        "learner_lab.edge_confidence",
    ),
)
