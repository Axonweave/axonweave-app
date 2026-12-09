"""Learner Lab endpoints (Stage B1). Every route needs an active session and writes are covered by
the app's CSRF protection (D-04). While `LEARNER_LAB_ENABLED` is off, everything except the
availability check answers 404."""

import uuid
from typing import Any

from fastapi import APIRouter, Depends, Query

from app.core.dependencies import ActiveUser, DbSession
from app.intelligence.flags import require_flag
from app.intelligence.learner_lab.api.schemas import (
    LearnerLabAbilityOut,
    LearnerLabAbilityResponse,
    LearnerLabBatchIn,
    LearnerLabBatchOut,
    LearnerLabBatchResponse,
    LearnerLabDeleteOut,
    LearnerLabDeleteResponse,
    LearnerLabDiagnosisOut,
    LearnerLabDiagnosisResponse,
    LearnerLabHintIn,
    LearnerLabHintOut,
    LearnerLabHintResponse,
    LearnerLabNudgeOut,
    LearnerLabNudgeResponse,
    LearnerLabPlanOut,
    LearnerLabPlanResponse,
    LearnerLabProfileOut,
    LearnerLabProfileResponse,
    LearnerLabSettingsIn,
    LearnerLabSettingsOut,
    LearnerLabSettingsResponse,
    LearnerLabShadowOut,
    LearnerLabShadowResponse,
)
from app.intelligence.learner_lab.service.ability import topic_abilities
from app.intelligence.learner_lab.service.diagnosis import diagnose_concept
from app.intelligence.learner_lab.service.hint_policy import hint_policy
from app.intelligence.learner_lab.service.nudge_preview import nudge_preview
from app.intelligence.learner_lab.service.revision_plan import (
    DEFAULT_BUDGET,
    MAX_BUDGET,
    MIN_BUDGET,
    revision_plan,
)
from app.intelligence.learner_lab.service.service import ClientEvent, LearnerEventService
from app.intelligence.learner_lab.service.shadow_mastery import shadow_mastery

router = APIRouter(prefix="/learner_lab", tags=["learner_lab"])


def _flag(key: str) -> list[Any]:
    """Route dependency: 404 while this idea's flag is off."""
    return [Depends(require_flag(f"learner_lab.{key}"))]


@router.get("/settings", response_model=LearnerLabSettingsResponse)
async def get_settings_view(current_user: ActiveUser, db: DbSession) -> LearnerLabSettingsResponse:
    """Whether study tracking exists on this server and whether this learner has allowed it."""
    data = await LearnerEventService(db).settings_view(current_user.id)
    return LearnerLabSettingsResponse(data=LearnerLabSettingsOut(**data))


@router.put("/settings", response_model=LearnerLabSettingsResponse, dependencies=_flag("event_log"))
async def put_settings(
    body: LearnerLabSettingsIn, current_user: ActiveUser, db: DbSession
) -> LearnerLabSettingsResponse:
    """The consent card and the "Learn from how I study" switch."""
    data = await LearnerEventService(db).set_tracking(current_user.id, body.tracking_enabled)
    return LearnerLabSettingsResponse(data=LearnerLabSettingsOut(**data))


@router.post(
    "/events/batch", response_model=LearnerLabBatchResponse, dependencies=_flag("event_log")
)
async def record_events(
    body: LearnerLabBatchIn, current_user: ActiveUser, db: DbSession
) -> LearnerLabBatchResponse:
    """Session marks from the browser. Stores nothing unless the learner has allowed tracking."""
    events = [ClientEvent(**e.model_dump()) for e in body.events]
    recorded = await LearnerEventService(db).record_batch(current_user.id, events)
    return LearnerLabBatchResponse(data=LearnerLabBatchOut(recorded=recorded))


@router.get("/profile", response_model=LearnerLabProfileResponse, dependencies=_flag("event_log"))
async def get_profile(current_user: ActiveUser, db: DbSession) -> LearnerLabProfileResponse:
    """A plain-English summary of how this learner studies, from their own recorded events."""
    data = await LearnerEventService(db).profile(current_user.id)
    return LearnerLabProfileResponse(data=LearnerLabProfileOut(**data))


@router.delete("/events", response_model=LearnerLabDeleteResponse, dependencies=_flag("event_log"))
async def delete_events(current_user: ActiveUser, db: DbSession) -> LearnerLabDeleteResponse:
    """Hard-delete every study event of this learner."""
    deleted = await LearnerEventService(db).delete_all(current_user.id)
    return LearnerLabDeleteResponse(data=LearnerLabDeleteOut(deleted=deleted))


@router.get(
    "/subjects/{subject_id}/mastery-shadow",
    response_model=LearnerLabShadowResponse,
    dependencies=_flag("shadow_mastery"),
)
async def get_mastery_shadow(
    subject_id: uuid.UUID, current_user: ActiveUser, db: DbSession
) -> LearnerLabShadowResponse:
    """Shadow mode only: the lab's mastery next to the app's own. Nothing else reads or uses it."""
    data = await shadow_mastery(db, current_user.id, subject_id)
    return LearnerLabShadowResponse(data=LearnerLabShadowOut(**data))


@router.get(
    "/subjects/{subject_id}/concepts/{concept_id}/diagnosis",
    response_model=LearnerLabDiagnosisResponse,
    dependencies=_flag("diagnosis"),
)
async def get_diagnosis(
    subject_id: uuid.UUID, concept_id: uuid.UUID, current_user: ActiveUser, db: DbSession
) -> LearnerLabDiagnosisResponse:
    """Earlier concepts most likely behind a struggle with this one. Possibilities, not findings."""
    data = await diagnose_concept(db, current_user.id, subject_id, concept_id)
    return LearnerLabDiagnosisResponse(data=LearnerLabDiagnosisOut(**data))


@router.get(
    "/subjects/{subject_id}/revision-plan",
    response_model=LearnerLabPlanResponse,
    dependencies=_flag("revision_plan"),
)
async def get_revision_plan(
    subject_id: uuid.UUID,
    current_user: ActiveUser,
    db: DbSession,
    minutes: int = Query(default=DEFAULT_BUDGET, ge=MIN_BUDGET, le=MAX_BUDGET),
) -> LearnerLabPlanResponse:
    """What to revise in the minutes you have. Read-only: nothing is scheduled."""
    data = await revision_plan(db, current_user.id, subject_id, minutes)
    return LearnerLabPlanResponse(data=LearnerLabPlanOut(**data))


@router.post(
    "/hint-policy", response_model=LearnerLabHintResponse, dependencies=_flag("hint_policy")
)
async def post_hint_policy(
    body: LearnerLabHintIn, current_user: ActiveUser, db: DbSession
) -> LearnerLabHintResponse:
    """How much help to give now. A pure decision: nothing is stored and no access is granted."""
    data = await hint_policy(db, current_user.id, **body.model_dump())
    return LearnerLabHintResponse(data=LearnerLabHintOut(**data))


@router.get("/ability", response_model=LearnerLabAbilityResponse, dependencies=_flag("elo_ratings"))
async def get_ability(current_user: ActiveUser, db: DbSession) -> LearnerLabAbilityResponse:
    """A rough rating per quiz topic from the caller's own graded answers. Never a grade."""
    data = await topic_abilities(db, current_user.id)
    return LearnerLabAbilityResponse(data=LearnerLabAbilityOut(**data))


@router.get(
    "/nudge-preview", response_model=LearnerLabNudgeResponse, dependencies=_flag("nudge_preview")
)
async def get_nudge_preview(current_user: ActiveUser, db: DbSession) -> LearnerLabNudgeResponse:
    """What the reminder scheduler would decide now. A preview: nothing is ever sent."""
    data = await nudge_preview(db, current_user.id)
    return LearnerLabNudgeResponse(data=LearnerLabNudgeOut(**data))
