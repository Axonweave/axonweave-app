"""Manifest of the trust module."""

from app.intelligence.shared.manifest import Manifest

MANIFEST = Manifest(
    name="trust",
    version="1.0.0",
    flags=(
        "trust.explain_why",
        "trust.privacy_dashboard",
        "trust.personal_experiments",
        "trust.local_profile",
    ),
)
