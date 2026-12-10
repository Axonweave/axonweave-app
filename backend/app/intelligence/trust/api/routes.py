"""trust endpoints, under /api/v1/intelligence/trust, each behind its own flag."""

from fastapi import APIRouter, Depends

from app.core.dependencies import ActiveUser, DbSession
from app.intelligence.flags import require_flag
from app.intelligence.shared.schemas import DeletedOut
from app.intelligence.trust.api.schemas import (
    TrustDeleteResponse,
    TrustExperimentOut,
    TrustExperimentResponse,
    TrustExperimentStartIn,
    TrustLocalDaysIn,
    TrustLocalProfileOut,
    TrustLocalProfileResponse,
    TrustLocalSwitchIn,
    TrustPrivacyOut,
    TrustPrivacyResponse,
    TrustSignalSwitchIn,
)
from app.intelligence.trust.service import experiments, local_profile
from app.intelligence.trust.service.privacy import dashboard, delete_signal_data, set_signal

router = APIRouter(prefix="/trust", tags=["trust"])
_privacy = [Depends(require_flag("trust.privacy_dashboard"))]


@router.get("/privacy", response_model=TrustPrivacyResponse, dependencies=_privacy)
async def get_privacy(current_user: ActiveUser, db: DbSession) -> TrustPrivacyResponse:
    """Every signal the app can record, whether it is on, and how much has been recorded."""
    return TrustPrivacyResponse(data=TrustPrivacyOut(**await dashboard(db, current_user.id)))


@router.put("/privacy/signals/{key}", response_model=TrustPrivacyResponse, dependencies=_privacy)
async def put_signal(
    key: str, body: TrustSignalSwitchIn, current_user: ActiveUser, db: DbSession
) -> TrustPrivacyResponse:
    """Switch one signal on or off. A switched-off signal records nothing."""
    data = await set_signal(db, current_user.id, key, body.on)
    return TrustPrivacyResponse(data=TrustPrivacyOut(**data))


@router.delete("/privacy/signals/{key}", response_model=TrustDeleteResponse, dependencies=_privacy)
async def delete_signal(key: str, current_user: ActiveUser, db: DbSession) -> TrustDeleteResponse:
    """Delete what was recorded under one signal."""
    deleted = await delete_signal_data(db, current_user.id, key)
    return TrustDeleteResponse(data=DeletedOut(deleted=deleted))


_experiments = [Depends(require_flag("trust.personal_experiments"))]


@router.get("/experiments", response_model=TrustExperimentResponse, dependencies=_experiments)
async def get_experiments(current_user: ActiveUser, db: DbSession) -> TrustExperimentResponse:
    """What can be tried, the running experiment, and the latest result with its uncertainty."""
    return TrustExperimentResponse(
        data=TrustExperimentOut(**await experiments.state(db, current_user.id))
    )


@router.post("/experiments", response_model=TrustExperimentResponse, dependencies=_experiments)
async def post_experiment(
    body: TrustExperimentStartIn, current_user: ActiveUser, db: DbSession
) -> TrustExperimentResponse:
    """Start a week without one feature (needs the learner's consent). Switched back on after."""
    data = await experiments.start(db, current_user.id, body.feature, body.consent)
    return TrustExperimentResponse(data=TrustExperimentOut(**data))


@router.post("/experiments/stop", response_model=TrustExperimentResponse, dependencies=_experiments)
async def post_experiment_stop(current_user: ActiveUser, db: DbSession) -> TrustExperimentResponse:
    """Stop early. The feature is switched back on and the result so far is shown."""
    return TrustExperimentResponse(
        data=TrustExperimentOut(**await experiments.stop(db, current_user.id))
    )


_local = [Depends(require_flag("trust.local_profile"))]


@router.get("/local-profile", response_model=TrustLocalProfileResponse, dependencies=_local)
async def get_local_profile(current_user: ActiveUser, db: DbSession) -> TrustLocalProfileResponse:
    """Whether the profile is built on this device, and the daily counts it has sent."""
    return TrustLocalProfileResponse(
        data=TrustLocalProfileOut(**await local_profile.view(db, current_user.id))
    )


@router.put("/local-profile", response_model=TrustLocalProfileResponse, dependencies=_local)
async def put_local_profile(
    body: TrustLocalSwitchIn, current_user: ActiveUser, db: DbSession
) -> TrustLocalProfileResponse:
    """Switch local-first on or off. While on, raw study events are not stored on the server."""
    data = await local_profile.set_enabled(db, current_user.id, body.enabled)
    return TrustLocalProfileResponse(data=TrustLocalProfileOut(**data))


@router.put("/local-profile/days", response_model=TrustLocalProfileResponse, dependencies=_local)
async def put_local_days(
    body: TrustLocalDaysIn, current_user: ActiveUser, db: DbSession
) -> TrustLocalProfileResponse:
    """Daily counts built on the device (study marks per day). Refused while switched off."""
    rows = [(d.day, d.events) for d in body.days]
    data = await local_profile.send_days(db, current_user.id, rows)
    return TrustLocalProfileResponse(data=TrustLocalProfileOut(**data))


@router.delete("/local-profile/days", response_model=TrustDeleteResponse, dependencies=_local)
async def delete_local_days(current_user: ActiveUser, db: DbSession) -> TrustDeleteResponse:
    """Delete the daily counts this device has sent."""
    return TrustDeleteResponse(
        data=DeletedOut(deleted=await local_profile.delete_days(db, current_user.id))
    )
