"""experience endpoints, under /api/v1/intelligence/experience, each behind its own flag."""

from fastapi import APIRouter, Depends

from app.core.dependencies import ActiveUser, DbSession
from app.intelligence.experience.api.schemas import (
    ExperienceActionOut,
    ExperienceTodayOut,
    ExperienceTodayResponse,
)
from app.intelligence.experience.service import today
from app.intelligence.flags import require_flag

router = APIRouter(prefix="/experience", tags=["experience"])


@router.get(
    "/today",
    response_model=ExperienceTodayResponse,
    dependencies=[Depends(require_flag("experience.today_screen"))],
)
async def get_today(current_user: ActiveUser, db: DbSession) -> ExperienceTodayResponse:
    """The best three next steps by value per minute, each with how long it takes and why."""
    data = await today.view(db, current_user)
    return ExperienceTodayResponse(
        data=ExperienceTodayOut(
            actions=[ExperienceActionOut(**a) for a in data["actions"]],
            exam_days=data["exam_days"],
            exam_subject=data["exam_subject"],
        )
    )
