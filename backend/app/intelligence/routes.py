"""Root router of the intelligence modules, mounted once under `/api/v1/intelligence`.

Each module adds its own router here. `GET /flags` tells the frontend which features are on for the
caller; screens render nothing for a flag that is off."""

from fastapi import APIRouter
from pydantic import BaseModel

from app.core.dependencies import ActiveUser
from app.intelligence.flags import enabled_keys
from app.intelligence.learner_lab.api.routes import router as learner_lab_router

router = APIRouter(prefix="/intelligence")
router.include_router(learner_lab_router)


class FlagsOut(BaseModel):
    enabled: list[str]


class FlagsResponse(BaseModel):
    success: bool = True
    data: FlagsOut


@router.get("/flags", response_model=FlagsResponse, tags=["intelligence"])
async def get_flags(current_user: ActiveUser) -> FlagsResponse:
    """The feature flags that are on for the current learner."""
    return FlagsResponse(data=FlagsOut(enabled=enabled_keys(str(current_user.id))))
