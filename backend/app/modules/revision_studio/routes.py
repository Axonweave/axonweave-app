"""Revision Studio routes (docs/REVISION_STUDIO.md). Every route needs an active session; the
subject is ownership-checked in the service, so a subject, topic or note that is not the caller's
is a 404. Writes are covered by the app's CSRF protection (D-04)."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends

from app.core.dependencies import ActiveUser, DbSession
from app.core.rate_limit import get_rate_limiter
from app.modules.revision_studio.schemas import (
    StudioNoteOut,
    StudioNotePatch,
    StudioNoteResponse,
    StudioNoteSourceOut,
    StudioOverviewOut,
    StudioOverviewResponse,
    StudioRecallOut,
    StudioRecallRequest,
    StudioRecallResponse,
    StudioRefreshOut,
    StudioRefreshResponse,
    StudioSessionItemOut,
    StudioSessionOut,
    StudioSessionResponse,
    StudioTopicDetailOut,
    StudioTopicDetailResponse,
    StudioTopicPatch,
    StudioVisitResponse,
)
from app.revision_studio.dispatch import RebuildDispatcher, get_rebuild_dispatcher
from app.revision_studio.service import NoteView, RevisionStudioService

router = APIRouter(prefix="/subjects/{subject_id}/revision-studio", tags=["revision-studio"])

Dispatcher = Annotated[RebuildDispatcher, Depends(get_rebuild_dispatcher)]


def _service(db: DbSession, dispatcher: RebuildDispatcher) -> RevisionStudioService:
    return RevisionStudioService(db, dispatcher, get_rate_limiter())


def note_out(view: NoteView) -> StudioNoteOut:
    n = view.note
    src = view.source
    return StudioNoteOut(
        id=n.id,
        topic_id=n.topic_id,
        concept_id=n.concept_id,
        title=n.title,
        body=n.body,
        body_source="user_edited" if n.body_source == "user_edited" else "generated",
        source_quote=n.source_quote,
        source_chunk_id=n.source_chunk_id,
        source=None
        if src is None
        else StudioNoteSourceOut(
            document_id=src[0], document_name=src[1], page_number=src[2], slide_number=src[3]
        ),
        sort_order=n.sort_order,
        state=view.state,  # type: ignore[arg-type]
        mastery_state=view.mastery_state,
        mastery_estimate=view.mastery_estimate,
        is_new=view.is_new,
    )


def _detail_out(data: dict) -> StudioTopicDetailOut:  # type: ignore[type-arg]
    notes = [note_out(v) for v in data["notes"]]
    return StudioTopicDetailOut.model_validate({**data, "notes": notes})


@router.get("", response_model=StudioOverviewResponse)
async def get_overview(
    subject_id: uuid.UUID, current_user: ActiveUser, db: DbSession, dispatcher: Dispatcher
) -> StudioOverviewResponse:
    data = await _service(db, dispatcher).overview(current_user.id, subject_id)
    return StudioOverviewResponse(data=StudioOverviewOut.model_validate(data))


@router.post("/refresh", response_model=StudioRefreshResponse, status_code=202)
async def refresh(
    subject_id: uuid.UUID, current_user: ActiveUser, db: DbSession, dispatcher: Dispatcher
) -> StudioRefreshResponse:
    """Rebuild the topics now and queue note generation for the worker."""
    data = await _service(db, dispatcher).refresh(current_user.id, subject_id)
    return StudioRefreshResponse(data=StudioRefreshOut.model_validate(data))


@router.get("/topics/{topic_id}", response_model=StudioTopicDetailResponse)
async def get_topic(
    subject_id: uuid.UUID,
    topic_id: uuid.UUID,
    current_user: ActiveUser,
    db: DbSession,
    dispatcher: Dispatcher,
) -> StudioTopicDetailResponse:
    data = await _service(db, dispatcher).topic_detail(current_user.id, subject_id, topic_id)
    return StudioTopicDetailResponse(data=_detail_out(data))


@router.patch("/topics/{topic_id}", response_model=StudioTopicDetailResponse)
async def patch_topic(
    subject_id: uuid.UUID,
    topic_id: uuid.UUID,
    body: StudioTopicPatch,
    current_user: ActiveUser,
    db: DbSession,
    dispatcher: Dispatcher,
) -> StudioTopicDetailResponse:
    data = await _service(db, dispatcher).set_layout(
        current_user.id, subject_id, topic_id, body.layout_override
    )
    return StudioTopicDetailResponse(data=_detail_out(data))


@router.patch("/notes/{note_id}", response_model=StudioNoteResponse)
async def patch_note(
    subject_id: uuid.UUID,
    note_id: uuid.UUID,
    body: StudioNotePatch,
    current_user: ActiveUser,
    db: DbSession,
    dispatcher: Dispatcher,
) -> StudioNoteResponse:
    view = await _service(db, dispatcher).edit_note(current_user.id, subject_id, note_id, body.body)
    return StudioNoteResponse(data=note_out(view))


@router.post("/notes/{note_id}/recall", response_model=StudioRecallResponse)
async def recall_note(
    subject_id: uuid.UUID,
    note_id: uuid.UUID,
    body: StudioRecallRequest,
    current_user: ActiveUser,
    db: DbSession,
    dispatcher: Dispatcher,
) -> StudioRecallResponse:
    data = await _service(db, dispatcher).recall(
        current_user.id, subject_id, note_id, body.result == "got_it", body.confidence
    )
    return StudioRecallResponse(
        data=StudioRecallOut.model_validate(
            {
                "note": note_out(data["note"]),
                "topic_id": data["topic_id"],
                "mastery": data["mastery"],
            }
        )
    )


@router.post("/visit", response_model=StudioVisitResponse)
async def record_visit(
    subject_id: uuid.UUID, current_user: ActiveUser, db: DbSession, dispatcher: Dispatcher
) -> StudioVisitResponse:
    """The learner looked at the studio: "new since you last visited" counts restart from now."""
    await _service(db, dispatcher).visit(current_user.id, subject_id)
    return StudioVisitResponse()


@router.post("/notes/{note_id}/seen", response_model=StudioNoteResponse)
async def mark_note_seen(
    subject_id: uuid.UUID,
    note_id: uuid.UUID,
    current_user: ActiveUser,
    db: DbSession,
    dispatcher: Dispatcher,
) -> StudioNoteResponse:
    view = await _service(db, dispatcher).mark_seen(current_user.id, subject_id, note_id)
    return StudioNoteResponse(data=note_out(view))


@router.get("/session", response_model=StudioSessionResponse)
async def get_session(
    subject_id: uuid.UUID, current_user: ActiveUser, db: DbSession, dispatcher: Dispatcher
) -> StudioSessionResponse:
    """A guided revision session: about ten minutes of the notes that need review most."""
    data = await _service(db, dispatcher).session(current_user.id, subject_id)
    items = [
        StudioSessionItemOut(
            note=note_out(i["note"]),
            topic_id=i["topic_id"],
            topic_title=i["topic_title"],
            reason=i["reason"],
        )
        for i in data["items"]
    ]
    return StudioSessionResponse(
        data=StudioSessionOut(
            minutes=data["minutes"], total_needing_review=data["total_needing_review"], items=items
        )
    )
