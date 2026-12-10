"""Consent and per-signal switches for one learner.

A flag says a feature exists; consent says this learner is tracked. Recording behaviour needs the
flag, the learner's "learn from how I study" consent AND the signal not switched off. Both pieces
live on `user_preferences`."""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user_preferences import UserPreferences


@dataclass(frozen=True)
class Consent:
    tracking: bool
    decided_at: datetime | None
    signals_off: frozenset[str]
    local_only: bool = False  # raw events stay on the learner's device

    def allows(self, signal_key: str | None) -> bool:
        """True when tracking is on and this signal is not switched off. No signal, no record."""
        return (
            self.tracking
            and not self.local_only
            and signal_key is not None
            and signal_key not in self.signals_off
        )


async def get_consent(db: AsyncSession, user_id: uuid.UUID) -> Consent:
    row = (
        await db.execute(
            select(
                UserPreferences.study_tracking_enabled,
                UserPreferences.study_tracking_decided_at,
                UserPreferences.signals_off,
                UserPreferences.local_profile,
            ).where(UserPreferences.user_id == user_id)
        )
    ).first()
    if row is None:
        return Consent(False, None, frozenset())
    return Consent(bool(row[0]), row[1], frozenset(str(k) for k in (row[2] or [])), bool(row[3]))
