"""tutor_policy endpoints, under /api/v1/intelligence/tutor_policy, each behind its own flag."""

from fastapi import APIRouter, Depends

from app.core.dependencies import ActiveUser, DbSession
from app.intelligence.flags import require_flag
from app.intelligence.tutor_policy.api.schemas import (
    TutorPolicyLanguageIn,
    TutorPolicyLanguageOut,
    TutorPolicyLanguageResponse,
    TutorPolicyTryFirstIn,
    TutorPolicyTryFirstOut,
    TutorPolicyTryFirstResponse,
)
from app.intelligence.tutor_policy.service import language_mix, try_first

router = APIRouter(prefix="/tutor_policy", tags=["tutor_policy"])
_try_first = [Depends(require_flag("tutor_policy.try_first"))]


@router.get("/try-first", response_model=TutorPolicyTryFirstResponse, dependencies=_try_first)
async def get_try_first(current_user: ActiveUser, db: DbSession) -> TutorPolicyTryFirstResponse:
    """The learner's try-first setting and whether to show the "Show me the answer" link."""
    return TutorPolicyTryFirstResponse(
        data=TutorPolicyTryFirstOut(**await try_first.state(db, current_user.id))
    )


@router.put("/try-first", response_model=TutorPolicyTryFirstResponse, dependencies=_try_first)
async def put_try_first(
    body: TutorPolicyTryFirstIn, current_user: ActiveUser, db: DbSession
) -> TutorPolicyTryFirstResponse:
    """Set try-first to on, light or off."""
    await try_first.set_mode(db, current_user.id, body.mode)
    return TutorPolicyTryFirstResponse(
        data=TutorPolicyTryFirstOut(**await try_first.state(db, current_user.id))
    )


_language = [Depends(require_flag("tutor_policy.language_mix"))]


@router.get("/language", response_model=TutorPolicyLanguageResponse, dependencies=_language)
async def get_language(current_user: ActiveUser, db: DbSession) -> TutorPolicyLanguageResponse:
    """The learner's preferred language mix and the choices."""
    return TutorPolicyLanguageResponse(
        data=TutorPolicyLanguageOut(
            mix=await language_mix.get_mix(db, current_user.id), options=language_mix.options()
        )
    )


@router.put("/language", response_model=TutorPolicyLanguageResponse, dependencies=_language)
async def put_language(
    body: TutorPolicyLanguageIn, current_user: ActiveUser, db: DbSession
) -> TutorPolicyLanguageResponse:
    """Set the language mix (must be one of the listed choices, else 422)."""
    mix = await language_mix.set_mix(db, current_user.id, body.mix)
    return TutorPolicyLanguageResponse(
        data=TutorPolicyLanguageOut(mix=mix, options=language_mix.options())
    )
