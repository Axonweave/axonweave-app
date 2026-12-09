"""The learner's own target retention, fitted from their review history."""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.intelligence.practice.core.personal_review_timing import Fit, Review, fit_retention
from app.models.revision import FlashcardReview

MAX_REVIEWS = 1000  # newest reviews considered


async def fit_for(db: AsyncSession, user_id: uuid.UUID, default: float) -> Fit:
    rows = await db.execute(
        select(
            FlashcardReview.rating,
            FlashcardReview.elapsed_days,
            FlashcardReview.scheduled_days,
            FlashcardReview.previous_state,
        )
        .where(FlashcardReview.user_id == user_id)
        .order_by(FlashcardReview.reviewed_at.desc())
        .limit(MAX_REVIEWS)
    )
    reviews = [
        Review(str(r[0]), int(r[1]), int(r[2]), (r[3] or {}).get("state") == "review")
        for r in rows.all()
    ]
    return fit_retention(reviews, default)


async def view(db: AsyncSession, user_id: uuid.UUID, default: float) -> dict[str, Any]:
    f = await fit_for(db, user_id, default)
    return {
        "default_retention": default,
        "retention": round(f.retention, 3),
        "basis": f.basis,
        "reviews": f.reviews,
        "observed": None if f.observed is None else round(f.observed, 3),
    }
