"""Manifest of the social module."""

from app.intelligence.shared.manifest import Manifest

MANIFEST = Manifest(
    name="social",
    version="1.0.0",
    flags=(
        "social.rooms",
        "social.challenges",
        "social.shared_maps",
        "social.mentor_digest",
    ),
)
