"""tutor_policy endpoints, under /api/v1/intelligence/tutor_policy, each behind its own flag."""

import uuid

from fastapi import APIRouter, Depends

from app.ai.orchestration.runtime import Runtime
from app.core.dependencies import ActiveUser, DbSession
from app.intelligence.flags import require_flag
from app.intelligence.tutor_policy.api.schemas import (
    TutorPolicyCardIn,
    TutorPolicyCardOut,
    TutorPolicyCardResponse,
    TutorPolicyCheckAnswerIn,
    TutorPolicyCheckAnswerOut,
    TutorPolicyCheckAnswerResponse,
    TutorPolicyCheckIn,
    TutorPolicyCheckOut,
    TutorPolicyCheckResponse,
    TutorPolicyLanguageIn,
    TutorPolicyLanguageOut,
    TutorPolicyLanguageResponse,
    TutorPolicySetOut,
    TutorPolicySetsResponse,
    TutorPolicyTeachBackIn,
    TutorPolicyTeachBackOut,
    TutorPolicyTeachBackResponse,
    TutorPolicyTryFirstIn,
    TutorPolicyTryFirstOut,
    TutorPolicyTryFirstResponse,
)
from app.intelligence.tutor_policy.service import (
    doubt_followup,
    doubt_to_card,
    language_mix,
    teach_back,
    try_first,
)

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


_followup = [Depends(require_flag("tutor_policy.doubt_followup"))]


@router.post("/doubt-check", response_model=TutorPolicyCheckResponse, dependencies=_followup)
async def post_doubt_check(
    body: TutorPolicyCheckIn, current_user: ActiveUser, db: DbSession, runtime: Runtime
) -> TutorPolicyCheckResponse:
    """One check question from the passage of the learner's own answer (404 if not theirs, 503 if
    no question could be written). The answer key is not returned."""
    data = await doubt_followup.start(
        db, runtime, current_user.id, body.message_id, body.selected_text
    )
    return TutorPolicyCheckResponse(data=TutorPolicyCheckOut(**data))


@router.post(
    "/doubt-check/{check_id}/answer",
    response_model=TutorPolicyCheckAnswerResponse,
    dependencies=_followup,
)
async def post_doubt_check_answer(
    check_id: uuid.UUID,
    body: TutorPolicyCheckAnswerIn,
    current_user: ActiveUser,
    db: DbSession,
) -> TutorPolicyCheckAnswerResponse:
    """Mark the choice. The first answer counts; it is recorded as the learner's evidence."""
    data = await doubt_followup.answer(db, current_user.id, check_id, body.choice)
    return TutorPolicyCheckAnswerResponse(data=TutorPolicyCheckAnswerOut(**data))


_card = [Depends(require_flag("tutor_policy.doubt_to_card"))]


@router.get("/card-sets", response_model=TutorPolicySetsResponse, dependencies=_card)
async def get_card_sets(current_user: ActiveUser, db: DbSession) -> TutorPolicySetsResponse:
    """The learner's own flashcard sets, to choose where a card goes."""
    rows = await doubt_to_card.sets(db, current_user.id)
    return TutorPolicySetsResponse(data=[TutorPolicySetOut(**r) for r in rows])


@router.post(
    "/doubt-card", response_model=TutorPolicyCardResponse, status_code=201, dependencies=_card
)
async def post_doubt_card(
    body: TutorPolicyCardIn, current_user: ActiveUser, db: DbSession, runtime: Runtime
) -> TutorPolicyCardResponse:
    """Add a flashcard made from a cleared doubt to one of the learner's own sets."""
    data = await doubt_to_card.make(
        db,
        runtime,
        current_user,
        body.message_id,
        body.set_id,
        body.passage,
        body.explanation,
    )
    return TutorPolicyCardResponse(data=TutorPolicyCardOut(**data))


_teach = [Depends(require_flag("tutor_policy.teach_back"))]


@router.post("/teach-back", response_model=TutorPolicyTeachBackResponse, dependencies=_teach)
async def post_teach_back(
    body: TutorPolicyTeachBackIn, current_user: ActiveUser, db: DbSession, runtime: Runtime
) -> TutorPolicyTeachBackResponse:
    """Grade the learner's own explanation of one of their concepts against its source (404 if not
    theirs). Only the score is recorded; the explanation text is dropped."""
    data = await teach_back.grade(db, runtime, current_user.id, body.concept_id, body.explanation)
    return TutorPolicyTeachBackResponse(data=TutorPolicyTeachBackOut(**data))
