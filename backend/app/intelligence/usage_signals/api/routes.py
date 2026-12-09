"""usage_signals endpoints, under /api/v1/intelligence/usage_signals. Behind the
`usage_signals.events` flag (404 while off)."""

import uuid

from fastapi import APIRouter, Depends

from app.core.dependencies import ActiveUser, DbSession
from app.intelligence.flags import require_flag
from app.intelligence.shared.consent import get_consent
from app.intelligence.shared.schemas import RecordedOut
from app.intelligence.shared.signals import all_signals, kinds_for_signal
from app.intelligence.usage_signals.api.schemas import (
    UsageSignalsAttentionOut,
    UsageSignalsAttentionResponse,
    UsageSignalsBatchIn,
    UsageSignalsBatchResponse,
    UsageSignalsDoubtOut,
    UsageSignalsDoubtsResponse,
    UsageSignalsEnactmentOut,
    UsageSignalsEnactmentResponse,
    UsageSignalsListOut,
    UsageSignalsListResponse,
    UsageSignalsRangeOut,
    UsageSignalsRangesResponse,
    UsageSignalsRepairOut,
    UsageSignalsRepairResponse,
    UsageSignalsShakyOut,
    UsageSignalsShakyResponse,
    UsageSignalsSignalOut,
)
from app.intelligence.usage_signals.service import attention, doubted, enactment, repair
from app.intelligence.usage_signals.service.recorder import UsageEvent, record_batch
from app.intelligence.usage_signals.service.response_time import shaky_concepts

_events = [Depends(require_flag("usage_signals.events"))]
router = APIRouter(prefix="/usage_signals", tags=["usage_signals"], dependencies=_events)


@router.post("/events", response_model=UsageSignalsBatchResponse)
async def post_events(
    body: UsageSignalsBatchIn, current_user: ActiveUser, db: DbSession
) -> UsageSignalsBatchResponse:
    """Usage marks from the browser. Stores nothing unless the learner has allowed tracking and the
    signal is on; never stores free text."""
    events = [UsageEvent(**e.model_dump()) for e in body.events]
    stored = await record_batch(db, current_user.id, events)
    return UsageSignalsBatchResponse(data=RecordedOut(recorded=stored))


@router.get("/signals", response_model=UsageSignalsListResponse)
async def get_signals(current_user: ActiveUser, db: DbSession) -> UsageSignalsListResponse:
    """Every signal the app can record, and whether this learner has it switched on."""
    consent = await get_consent(db, current_user.id)
    return UsageSignalsListResponse(
        data=UsageSignalsListOut(
            tracking_enabled=consent.tracking,
            signals=[
                UsageSignalsSignalOut(
                    key=s.key,
                    description=s.description,
                    module=s.module,
                    on=s.key not in consent.signals_off,
                    kinds=kinds_for_signal(s.key),
                )
                for s in all_signals()
            ],
        )
    )


@router.get(
    "/response-time",
    response_model=UsageSignalsShakyResponse,
    dependencies=[Depends(require_flag("usage_signals.response_time"))],
)
async def get_response_time(current_user: ActiveUser, db: DbSession) -> UsageSignalsShakyResponse:
    """Concepts the learner answers correctly but slowly, compared with their own usual pace."""
    return UsageSignalsShakyResponse(
        data=UsageSignalsShakyOut(**await shaky_concepts(db, current_user.id))
    )


@router.post(
    "/enactment-check",
    response_model=UsageSignalsEnactmentResponse,
    dependencies=[Depends(require_flag("usage_signals.enactment_gap"))],
)
async def post_enactment_check(
    current_user: ActiveUser, db: DbSession
) -> UsageSignalsEnactmentResponse:
    """Should the app offer a short recall now? Recorded, so at most once per session."""
    return UsageSignalsEnactmentResponse(
        data=UsageSignalsEnactmentOut(**await enactment.check(db, current_user.id))
    )


@router.get(
    "/attention",
    response_model=UsageSignalsAttentionResponse,
    dependencies=[Depends(require_flag("usage_signals.attention_chunking"))],
)
async def get_attention(current_user: ActiveUser, db: DbSession) -> UsageSignalsAttentionResponse:
    """How long a piece of study to offer, from the learner's own focus history."""
    return UsageSignalsAttentionResponse(
        data=UsageSignalsAttentionOut(**await attention.advice(db, current_user.id))
    )


@router.get(
    "/repair-styles",
    response_model=UsageSignalsRepairResponse,
    dependencies=[Depends(require_flag("usage_signals.repair_signal"))],
)
async def get_repair_styles(current_user: ActiveUser, db: DbSession) -> UsageSignalsRepairResponse:
    """Which explanation styles need fewer re-asks for this learner."""
    return UsageSignalsRepairResponse(
        data=UsageSignalsRepairOut(**await repair.styles(db, current_user.id))
    )


_doubted = [Depends(require_flag("usage_signals.doubted_passages"))]


@router.get("/doubted-passages", response_model=UsageSignalsDoubtsResponse, dependencies=_doubted)
async def get_my_doubts(current_user: ActiveUser, db: DbSession) -> UsageSignalsDoubtsResponse:
    """ "My doubts": the learner's newest doubted passages."""
    rows = await doubted.my_doubts(db, current_user.id)
    return UsageSignalsDoubtsResponse(data=[UsageSignalsDoubtOut(**r) for r in rows])


@router.get(
    "/doubted-passages/messages/{message_id}",
    response_model=UsageSignalsRangesResponse,
    dependencies=_doubted,
)
async def get_message_doubts(
    message_id: uuid.UUID, current_user: ActiveUser, db: DbSession
) -> UsageSignalsRangesResponse:
    """Doubted ranges of one answer, for the underline. Only the owner's; empty otherwise."""
    rows = await doubted.for_message(db, current_user.id, message_id)
    return UsageSignalsRangesResponse(data=[UsageSignalsRangeOut(**r) for r in rows])
