"""practice endpoints, under /api/v1/intelligence/practice, each behind its own flag."""

from fastapi import APIRouter, Depends

from app.core.config import get_settings
from app.core.dependencies import ActiveUser, DbSession
from app.intelligence.flags import require_flag
from app.intelligence.practice.api.schemas import (
    PracticeFadeIn,
    PracticeFadeOut,
    PracticeFadeResponse,
    PracticeTimingOut,
    PracticeTimingResponse,
)
from app.intelligence.practice.service import fading, personal_review_timing

router = APIRouter(prefix="/practice", tags=["practice"])


@router.get(
    "/review-timing",
    response_model=PracticeTimingResponse,
    dependencies=[Depends(require_flag("practice.personal_review_timing"))],
)
async def get_review_timing(current_user: ActiveUser, db: DbSession) -> PracticeTimingResponse:
    """The review target retention fitted to this learner, and what it rests on."""
    default = get_settings().revision_desired_retention
    data = await personal_review_timing.view(db, current_user.id, default)
    return PracticeTimingResponse(data=PracticeTimingOut(**data))


@router.post(
    "/fade",
    response_model=PracticeFadeResponse,
    dependencies=[Depends(require_flag("practice.fading"))],
)
async def post_fade(
    body: PracticeFadeIn, current_user: ActiveUser, db: DbSession
) -> PracticeFadeResponse:
    """A Revision Studio note with more words hidden as mastery rises (404 if not the learner's)."""
    data = await fading.faded_note(db, current_user.id, body.subject_id, body.note_id)
    return PracticeFadeResponse(data=PracticeFadeOut(**data))
