"""learner_model endpoints, under /api/v1/intelligence/learner_model, each behind its flag."""

import uuid

from fastapi import APIRouter, Depends

from app.ai.orchestration.runtime import Runtime
from app.core.dependencies import ActiveUser, DbSession
from app.intelligence.flags import require_flag
from app.intelligence.learner_model.api.schemas import (
    LearnerModelCalibrationOut,
    LearnerModelCalibrationResponse,
    LearnerModelClusterOut,
    LearnerModelClustersResponse,
    LearnerModelEnergyIn,
    LearnerModelEnergyOut,
    LearnerModelEnergyResponse,
    LearnerModelExamIn,
    LearnerModelInsightOut,
    LearnerModelInsightsResponse,
    LearnerModelMemoryOut,
    LearnerModelMemoryResponse,
    LearnerModelOnboardingIn,
    LearnerModelOnboardingOut,
    LearnerModelOnboardingResponse,
    LearnerModelPairOut,
    LearnerModelPairsResponse,
    LearnerModelStrengthOut,
    LearnerModelStrengthsResponse,
)
from app.intelligence.learner_model.service import (
    calibration,
    concept_forgetting,
    energy,
    hidden_strength,
    insights,
    interference,
    misconceptions,
    onboarding,
)

router = APIRouter(prefix="/learner_model", tags=["learner_model"])
_onboarding = [Depends(require_flag("learner_model.onboarding"))]


def _out(data: dict) -> LearnerModelOnboardingResponse:  # type: ignore[type-arg]
    return LearnerModelOnboardingResponse(data=LearnerModelOnboardingOut(**data))


@router.get("/onboarding", response_model=LearnerModelOnboardingResponse, dependencies=_onboarding)
async def get_onboarding(current_user: ActiveUser, db: DbSession) -> LearnerModelOnboardingResponse:
    return _out(await onboarding.view(db, current_user.id))


@router.put("/onboarding", response_model=LearnerModelOnboardingResponse, dependencies=_onboarding)
async def put_onboarding(
    body: LearnerModelOnboardingIn, current_user: ActiveUser, db: DbSession
) -> LearnerModelOnboardingResponse:
    return _out(
        await onboarding.save(
            db, current_user.id, body.goal, body.preferred_start_hour, body.preferred_end_hour
        )
    )


@router.post(
    "/onboarding/skip", response_model=LearnerModelOnboardingResponse, dependencies=_onboarding
)
async def post_skip(current_user: ActiveUser, db: DbSession) -> LearnerModelOnboardingResponse:
    return _out(await onboarding.skip(db, current_user.id))


@router.put(
    "/onboarding/exams/{subject_id}",
    response_model=LearnerModelOnboardingResponse,
    dependencies=_onboarding,
)
async def put_exam(
    subject_id: uuid.UUID, body: LearnerModelExamIn, current_user: ActiveUser, db: DbSession
) -> LearnerModelOnboardingResponse:
    return _out(await onboarding.set_exam(db, current_user.id, subject_id, body.exam_date))


@router.get(
    "/calibration",
    response_model=LearnerModelCalibrationResponse,
    dependencies=[Depends(require_flag("learner_model.calibration"))],
)
async def get_calibration(
    current_user: ActiveUser, db: DbSession
) -> LearnerModelCalibrationResponse:
    """How well the learner's stated confidence matches how often they are right."""
    return LearnerModelCalibrationResponse(
        data=LearnerModelCalibrationOut(**await calibration.view(db, current_user.id))
    )


@router.get(
    "/hidden-strengths",
    response_model=LearnerModelStrengthsResponse,
    dependencies=[Depends(require_flag("learner_model.hidden_strength"))],
)
async def get_hidden_strengths(
    current_user: ActiveUser, db: DbSession
) -> LearnerModelStrengthsResponse:
    """Concepts the learner feels unsure about but usually answers correctly."""
    rows = await hidden_strength.view(db, current_user.id)
    return LearnerModelStrengthsResponse(data=[LearnerModelStrengthOut(**r) for r in rows])


@router.get(
    "/concept-memory",
    response_model=LearnerModelMemoryResponse,
    dependencies=[Depends(require_flag("learner_model.concept_forgetting"))],
)
async def get_concept_memory(current_user: ActiveUser, db: DbSession) -> LearnerModelMemoryResponse:
    """Predicted recall per concept, from the learner's flashcard review schedule."""
    rows = await concept_forgetting.view(db, current_user.id)
    return LearnerModelMemoryResponse(data=[LearnerModelMemoryOut(**r) for r in rows])


@router.get(
    "/subjects/{subject_id}/interference",
    response_model=LearnerModelPairsResponse,
    dependencies=[Depends(require_flag("learner_model.interference"))],
)
async def get_interference(
    subject_id: uuid.UUID, current_user: ActiveUser, db: DbSession
) -> LearnerModelPairsResponse:
    """Concept pairs in a subject the learner tends to mix up (404 if the subject is not theirs)."""
    rows = await interference.view(db, current_user.id, subject_id)
    return LearnerModelPairsResponse(data=[LearnerModelPairOut(**r) for r in rows])


_miscon = [Depends(require_flag("learner_model.misconceptions"))]


@router.get(
    "/subjects/{subject_id}/misconceptions",
    response_model=LearnerModelClustersResponse,
    dependencies=_miscon,
)
async def get_misconceptions(
    subject_id: uuid.UUID, current_user: ActiveUser, db: DbSession
) -> LearnerModelClustersResponse:
    """Groups of concepts the learner mixes up, with labels where they have been written."""
    rows = await misconceptions.view(db, current_user.id, subject_id)
    return LearnerModelClustersResponse(data=[LearnerModelClusterOut(**r) for r in rows])


@router.post(
    "/subjects/{subject_id}/misconceptions/refresh",
    response_model=LearnerModelClustersResponse,
    dependencies=_miscon,
)
async def refresh_misconceptions(
    subject_id: uuid.UUID, current_user: ActiveUser, db: DbSession, runtime: Runtime
) -> LearnerModelClustersResponse:
    """Ask the model to name groups with no label yet. They stay unnamed if no model answers."""
    rows = await misconceptions.refresh(db, runtime, current_user.id, subject_id)
    return LearnerModelClustersResponse(data=[LearnerModelClusterOut(**r) for r in rows])


_insights = [Depends(require_flag("learner_model.insight_cards"))]


@router.get("/insights", response_model=LearnerModelInsightsResponse, dependencies=_insights)
async def get_insights(current_user: ActiveUser, db: DbSession) -> LearnerModelInsightsResponse:
    """Up to three notes about the learner's own patterns, each with its evidence."""
    rows = await insights.view(db, current_user.id)
    return LearnerModelInsightsResponse(data=[LearnerModelInsightOut(**r) for r in rows])


@router.delete("/insights/{key}", status_code=204, dependencies=_insights)
async def dismiss_insight(key: str, current_user: ActiveUser, db: DbSession) -> None:
    """Hide one insight card from now on."""
    await insights.dismiss(db, current_user.id, key)


_energy = [Depends(require_flag("learner_model.energy_checkin"))]


@router.get("/energy", response_model=LearnerModelEnergyResponse, dependencies=_energy)
async def get_energy(current_user: ActiveUser, db: DbSession) -> LearnerModelEnergyResponse:
    """Today's energy tap and what it means for a session. Level is null when there is none."""
    return LearnerModelEnergyResponse(
        data=LearnerModelEnergyOut(**await energy.current(db, current_user.id))
    )


@router.put("/energy", response_model=LearnerModelEnergyResponse, dependencies=_energy)
async def put_energy(
    body: LearnerModelEnergyIn, current_user: ActiveUser, db: DbSession
) -> LearnerModelEnergyResponse:
    """Save a 1 to 5 tap. Stored only when the learner has allowed tracking."""
    data = await energy.record(db, current_user.id, body.level)
    return LearnerModelEnergyResponse(data=LearnerModelEnergyOut(**data))
