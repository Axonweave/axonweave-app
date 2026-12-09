"""The manifest every intelligence module declares: its name, version and the flags it owns."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Manifest:
    name: str
    version: str
    flags: tuple[str, ...]  # flag keys this module declares in flags.json
