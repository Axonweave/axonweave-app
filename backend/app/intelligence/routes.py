"""Root router of the intelligence modules, mounted once under `/api/v1/intelligence`.

Each module adds its own router here. `GET /flags` tells the frontend which features are on for the
caller; screens render nothing for a flag that is off."""

from fastapi import APIRouter
from pydantic import BaseModel

from app.core.dependencies import ActiveUser
from app.intelligence.experience.api.routes import router as experience_router
from app.intelligence.flags import enabled_keys
from app.intelligence.graph_learning.api.routes import router as graph_learning_router
from app.intelligence.inputs.api.routes import router as inputs_router
from app.intelligence.learner_lab import signals as _lab_signals  # noqa: F401
from app.intelligence.learner_lab.api.routes import router as learner_lab_router
from app.intelligence.learner_model.api.routes import router as learner_model_router
from app.intelligence.planning.api.routes import router as planning_router
from app.intelligence.practice.api.routes import router as practice_router
from app.intelligence.social.api.routes import router as social_router
from app.intelligence.trust.api.routes import router as trust_router
from app.intelligence.tutor_policy.api.routes import router as tutor_policy_router
from app.intelligence.usage_signals.api.routes import router as usage_signals_router

router = APIRouter(prefix="/intelligence")
router.include_router(learner_lab_router)
router.include_router(usage_signals_router)
router.include_router(trust_router)
router.include_router(learner_model_router)
router.include_router(experience_router)
router.include_router(planning_router)
router.include_router(practice_router)
router.include_router(graph_learning_router)
router.include_router(inputs_router)
router.include_router(social_router)
router.include_router(tutor_policy_router)


class FlagsOut(BaseModel):
    enabled: list[str]


class FlagsResponse(BaseModel):
    success: bool = True
    data: FlagsOut


@router.get("/flags", response_model=FlagsResponse, tags=["intelligence"])
async def get_flags(current_user: ActiveUser) -> FlagsResponse:
    """The feature flags that are on for the current learner."""
    return FlagsResponse(data=FlagsOut(enabled=enabled_keys(str(current_user.id))))
