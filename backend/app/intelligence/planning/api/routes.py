"""planning endpoints, under /api/v1/intelligence/planning, each behind its own flag."""

from fastapi import APIRouter, Depends, Query, Response

from app.core.dependencies import ActiveUser, DbSession
from app.intelligence.flags import require_flag
from app.intelligence.planning.api.schemas import (
    PlanningCalendarIn,
    PlanningCalendarOut,
    PlanningCalendarResponse,
    PlanningExamWeekOut,
    PlanningExamWeekResponse,
    PlanningForecastOut,
    PlanningForecastResponse,
    PlanningSlotOut,
    PlanningSlotsOut,
    PlanningSlotsResponse,
    PlanningWeekOut,
    PlanningWeekResponse,
)
from app.intelligence.planning.service import calendar, exam_week, multi_subject, readiness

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


_calendar = [Depends(require_flag("planning.calendar"))]


@router.put("/calendar", response_model=PlanningCalendarResponse, dependencies=_calendar)
async def put_calendar(
    body: PlanningCalendarIn, current_user: ActiveUser, db: DbSession
) -> PlanningCalendarResponse:
    """Replace the learner's calendar with the busy times in an uploaded .ics file."""
    return PlanningCalendarResponse(
        data=PlanningCalendarOut(**await calendar.upload(db, current_user, body.ics))
    )


@router.delete("/calendar", status_code=204, dependencies=_calendar)
async def delete_calendar(current_user: ActiveUser, db: DbSession) -> Response:
    """Forget the stored calendar blocks."""
    await calendar.clear(db, current_user)
    return Response(status_code=204)


@router.get("/calendar/slots", response_model=PlanningSlotsResponse, dependencies=_calendar)
async def get_slots(
    current_user: ActiveUser,
    db: DbSession,
    minutes: int = Query(default=30, ge=10, le=240),
) -> PlanningSlotsResponse:
    """Suggested study slots in the next week that avoid the busy times."""
    data = await calendar.slots(db, current_user, minutes)
    return PlanningSlotsResponse(
        data=PlanningSlotsOut(
            has_calendar=data["has_calendar"], slots=[PlanningSlotOut(**x) for x in data["slots"]]
        )
    )
