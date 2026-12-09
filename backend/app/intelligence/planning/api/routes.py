"""planning endpoints, under /api/v1/intelligence/planning, each behind its own flag."""

from fastapi import APIRouter, Depends

from app.core.dependencies import ActiveUser, DbSession
from app.intelligence.flags import require_flag
from app.intelligence.planning.api.schemas import PlanningForecastOut, PlanningForecastResponse
from app.intelligence.planning.service import readiness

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
