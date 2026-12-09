"""planning endpoints, under /api/v1/intelligence/planning, each behind its own flag."""

from fastapi import APIRouter, Depends, Query

from app.core.dependencies import ActiveUser, DbSession
from app.intelligence.flags import require_flag
from app.intelligence.planning.api.schemas import (
    PlanningExamWeekOut,
    PlanningExamWeekResponse,
    PlanningForecastOut,
    PlanningForecastResponse,
    PlanningWeekOut,
    PlanningWeekResponse,
)
from app.intelligence.planning.service import exam_week, multi_subject, readiness

router = APIRouter(prefix="/planning", tags=["planning"])


@router.get(
    "/forecast",
    response_model=PlanningForecastResponse,
    dependencies=[Depends(require_flag("planning.readiness_forecast"))],
)
async def get_forecast(current_user: ActiveUser, db: DbSession) -> PlanningForecastResponse:
    """Forecast readiness on exam day, as a range, for each subject with a future exam date."""
    rows = await readiness.view(db, current_user.id)
    return PlanningForecastResponse(data=[PlanningForecastOut(**r) for r in rows])


@router.get(
    "/exam-week",
    response_model=PlanningExamWeekResponse,
    dependencies=[Depends(require_flag("planning.exam_week_mode"))],
)
async def get_exam_week(current_user: ActiveUser, db: DbSession) -> PlanningExamWeekResponse:
    """Whether to show exam-week mode for the nearest exam, with a compact revision length."""
    return PlanningExamWeekResponse(
        data=PlanningExamWeekOut(**await exam_week.view(db, current_user.id))
    )


@router.get(
    "/week",
    response_model=PlanningWeekResponse,
    dependencies=[Depends(require_flag("planning.multi_subject"))],
)
async def get_week(
    current_user: ActiveUser,
    db: DbSession,
    minutes: int = Query(default=multi_subject.DEFAULT_WEEK_MINUTES, ge=30, le=2400),
) -> PlanningWeekResponse:
    """A weekly plan: minutes per subject with an upcoming exam, for the minutes given."""
    return PlanningWeekResponse(
        data=PlanningWeekOut(**await multi_subject.view(db, current_user.id, minutes))
    )
