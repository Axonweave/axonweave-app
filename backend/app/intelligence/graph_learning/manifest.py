"""Manifest of the graph_learning module."""

from app.intelligence.shared.manifest import Manifest

MANIFEST = Manifest(
    name="graph_learning",
    version="1.0.0",
    flags=(
        "graph_learning.layout_from_recall",
        "graph_learning.learner_graph",
        "graph_learning.cross_subject",
    ),
)
