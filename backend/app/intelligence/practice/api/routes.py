"""practice endpoints, under /api/v1/intelligence/practice, each behind its own flag."""

import uuid

from fastapi import APIRouter, Depends, Query

from app.ai.orchestration.runtime import Runtime
from app.core.config import get_settings
from app.core.dependencies import ActiveUser, DbSession
from app.intelligence.flags import require_flag
from app.intelligence.practice.api.schemas import (
    PracticeAdaptiveOut,
    PracticeAdaptiveResponse,
    PracticeConceptMixOut,
    PracticeDebriefOut,
    PracticeDebriefResponse,
    PracticeEffortOut,
    PracticeEffortResponse,
    PracticeFadeIn,
    PracticeFadeOut,
    PracticeFadeResponse,
    PracticeFeedCardOut,
    PracticeFeedOut,
    PracticeFeedResponse,
    PracticeFlawAnswerIn,
    PracticeFlawAnswerOut,
    PracticeFlawAnswerResponse,
    PracticeFlawIn,
    PracticeFlawOut,
    PracticeFlawResponse,
    PracticeFormatOut,
    PracticeFormatResponse,
    PracticeMixResponse,
    PracticePickOut,
    PracticePressureCardOut,
    PracticePressureOut,
    PracticePressureResponse,
    PracticeRatioOut,
    PracticeRatioResponse,
    PracticeRewriteOut,
    PracticeRewriteResponse,
    PracticeRewriteStateOut,
    PracticeStreakOut,
    PracticeStreakResponse,
    PracticeTimingOut,
    PracticeTimingResponse,
    PracticeVivaQuestionOut,
    PracticeVivaResponse,
)
from app.intelligence.practice.service import (
    adaptive_quiz,
    effort_rewards,
    fading,
    format_bandit,
    interleaving,
    personal_review_timing,
    pressure_rehearsal,
    recall_feed,
    rewrite_forgotten,
    spot_mistake,
    streak_recovery,
    thinking_ratio,
    voice_viva,
)

router = APIRouter(prefix="/practice", tags=["practice"])


@router.get(
    "/review-timing",
    response_model=PracticeTimingResponse,
    dependencies=[Depends(require_flag("practice.personal_review_timing"))],
)
async def get_review_timing(current_user: ActiveUser, db: DbSession) -> PracticeTimingResponse:
    """The review target retention fitted to this learner, and what it rests on."""
    default = get_settings().revision_desired_retention
    data = await personal_review_timing.view(db, current_user.id, default)
    return PracticeTimingResponse(data=PracticeTimingOut(**data))


@router.post(
    "/fade",
    response_model=PracticeFadeResponse,
    dependencies=[Depends(require_flag("practice.fading"))],
)
async def post_fade(
    body: PracticeFadeIn, current_user: ActiveUser, db: DbSession
) -> PracticeFadeResponse:
    """A Revision Studio note with more words hidden as mastery rises (404 if not the learner's)."""
    data = await fading.faded_note(db, current_user.id, body.subject_id, body.note_id)
    return PracticeFadeResponse(data=PracticeFadeOut(**data))


@router.get(
    "/subjects/{subject_id}/interleaving",
    response_model=PracticeMixResponse,
    dependencies=[Depends(require_flag("practice.interleaving"))],
)
async def get_interleaving(
    subject_id: uuid.UUID, current_user: ActiveUser, db: DbSession
) -> PracticeMixResponse:
    """Which concepts of a subject are practised mixed with others and which in blocks."""
    rows = await interleaving.mix_view(db, current_user.id, subject_id)
    return PracticeMixResponse(data=[PracticeConceptMixOut(**r) for r in rows])


@router.get(
    "/conversations/{conversation_id}/thinking-ratio",
    response_model=PracticeRatioResponse,
    dependencies=[Depends(require_flag("practice.thinking_ratio"))],
)
async def get_thinking_ratio(
    conversation_id: uuid.UUID, current_user: ActiveUser, db: DbSession
) -> PracticeRatioResponse:
    """Who wrote how much in a tutor conversation (counts only). Not the learner's: 404."""
    data = await thinking_ratio.view(db, current_user.id, conversation_id)
    return PracticeRatioResponse(data=PracticeRatioOut(**data))


@router.get(
    "/streak",
    response_model=PracticeStreakResponse,
    dependencies=[Depends(require_flag("practice.streak_recovery"))],
)
async def get_streak(current_user: ActiveUser, db: DbSession) -> PracticeStreakResponse:
    """Today's gentle goal: it shrinks after missed days and never shames."""
    return PracticeStreakResponse(
        data=PracticeStreakOut(**await streak_recovery.view(db, current_user))
    )


@router.get(
    "/effort",
    response_model=PracticeEffortResponse,
    dependencies=[Depends(require_flag("practice.effort_rewards"))],
)
async def get_effort(current_user: ActiveUser, db: DbSession) -> PracticeEffortResponse:
    """Points for recall attempts and spaced reviews today and this week. Time spent earns none."""
    return PracticeEffortResponse(
        data=PracticeEffortOut(**await effort_rewards.view(db, current_user.id))
    )


@router.get(
    "/quizzes/{quiz_id}/adaptive",
    response_model=PracticeAdaptiveResponse,
    dependencies=[Depends(require_flag("practice.adaptive_quiz"))],
)
async def get_adaptive(
    quiz_id: uuid.UUID, current_user: ActiveUser, db: DbSession
) -> PracticeAdaptiveResponse:
    """The ten questions of one of the learner's quizzes that tell the most about what they know."""
    data = await adaptive_quiz.suggest(db, current_user.id, quiz_id)
    return PracticeAdaptiveResponse(
        data=PracticeAdaptiveOut(
            total=data["total"], picks=[PracticePickOut(**x) for x in data["picks"]]
        )
    )


def _rewrite_out(data: dict) -> PracticeRewriteResponse:  # type: ignore[type-arg]
    latest = data["latest"]
    return PracticeRewriteResponse(
        data=PracticeRewriteStateOut(
            eligible=data["eligible"],
            latest=PracticeRewriteOut(**latest) if latest else None,
        )
    )


_rewrite_flag = [Depends(require_flag("practice.rewrite_forgotten"))]


@router.get(
    "/notes/{note_id}/rewrite", response_model=PracticeRewriteResponse, dependencies=_rewrite_flag
)
async def get_rewrite(
    note_id: uuid.UUID, current_user: ActiveUser, db: DbSession
) -> PracticeRewriteResponse:
    """The latest rewrite of a note and whether another is due (404 if not the learner's note)."""
    return _rewrite_out(await rewrite_forgotten.view(db, current_user.id, note_id))


@router.post(
    "/notes/{note_id}/rewrite", response_model=PracticeRewriteResponse, dependencies=_rewrite_flag
)
async def post_rewrite(
    note_id: uuid.UUID, current_user: ActiveUser, db: DbSession, runtime: Runtime
) -> PracticeRewriteResponse:
    """Write a fresh version of a note forgotten twice. The original note is never changed."""
    return _rewrite_out(await rewrite_forgotten.rewrite(db, runtime, current_user.id, note_id))


_spot = [Depends(require_flag("practice.spot_mistake"))]


@router.post("/spot-mistake", response_model=PracticeFlawResponse, dependencies=_spot)
async def post_spot_mistake(
    body: PracticeFlawIn, current_user: ActiveUser, db: DbSession, runtime: Runtime
) -> PracticeFlawResponse:
    """A short explanation of one of the learner's concepts with one deliberate mistake. Which
    sentence is wrong is not returned until the learner answers."""
    data = await spot_mistake.start(db, runtime, current_user.id, body.concept_id)
    return PracticeFlawResponse(data=PracticeFlawOut(**data))


@router.post(
    "/spot-mistake/{exercise_id}/answer",
    response_model=PracticeFlawAnswerResponse,
    dependencies=_spot,
)
async def post_spot_mistake_answer(
    exercise_id: uuid.UUID,
    body: PracticeFlawAnswerIn,
    current_user: ActiveUser,
    db: DbSession,
) -> PracticeFlawAnswerResponse:
    """Mark the learner's choice and show the corrected sentence."""
    data = await spot_mistake.answer(db, current_user.id, exercise_id, body.choice)
    return PracticeFlawAnswerResponse(data=PracticeFlawAnswerOut(**data))


@router.get(
    "/recall-feed",
    response_model=PracticeFeedResponse,
    dependencies=[Depends(require_flag("practice.recall_feed"))],
)
async def get_recall_feed(
    current_user: ActiveUser,
    db: DbSession,
    size: int | None = Query(default=None, ge=1, le=20),
) -> PracticeFeedResponse:
    """A short, finite list of the learner's due cards, most likely forgotten first."""
    data = await recall_feed.feed(db, current_user, size)
    return PracticeFeedResponse(
        data=PracticeFeedOut(
            cards=[PracticeFeedCardOut(**c) for c in data["cards"]],
            total_due=data["total_due"],
            size=data["size"],
        )
    )


_pressure = [Depends(require_flag("practice.pressure_rehearsal"))]


@router.get("/pressure", response_model=PracticePressureResponse, dependencies=_pressure)
async def get_pressure(
    current_user: ActiveUser,
    db: DbSession,
    minutes: int | None = Query(default=None, ge=5, le=30),
    subject_id: uuid.UUID | None = None,
) -> PracticePressureResponse:
    """A timed set of the learner's weakest reviewed cards for the minutes chosen."""
    data = await pressure_rehearsal.build(db, current_user, minutes, subject_id)
    return PracticePressureResponse(
        data=PracticePressureOut(
            minutes=data["minutes"],
            seconds_per_card=data["seconds_per_card"],
            cards=[PracticePressureCardOut(**c) for c in data["cards"]],
        )
    )


@router.get("/pressure/debrief", response_model=PracticeDebriefResponse, dependencies=_pressure)
async def get_pressure_debrief(
    current_user: ActiveUser,
    total: int = Query(ge=0, le=100),
    got: int = Query(ge=0, le=100),
    unanswered: int = Query(default=0, ge=0, le=100),
) -> PracticeDebriefResponse:
    """A calm debrief line for a finished rehearsal (the counts come from the page)."""
    return PracticeDebriefResponse(
        data=PracticeDebriefOut(message=pressure_rehearsal.summary(total, got, unanswered))
    )


@router.get(
    "/format",
    response_model=PracticeFormatResponse,
    dependencies=[Depends(require_flag("practice.format_bandit"))],
)
async def get_format(current_user: ActiveUser, db: DbSession) -> PracticeFormatResponse:
    """Which study format to try today, learned from how this learner's later recall went."""
    return PracticeFormatResponse(
        data=PracticeFormatOut(**await format_bandit.view(db, current_user.id))
    )


@router.post(
    "/viva/question",
    response_model=PracticeVivaResponse,
    dependencies=[Depends(require_flag("practice.voice_viva"))],
)
async def post_viva_question(
    body: PracticeFlawIn, current_user: ActiveUser, db: DbSession, runtime: Runtime
) -> PracticeVivaResponse:
    """One spoken-exam question about one of the learner's concepts (404 if not theirs). The
    answer is marked by the teach-back endpoint; no audio is stored or sent."""
    data = await voice_viva.ask(db, runtime, current_user.id, body.concept_id)
    return PracticeVivaResponse(data=PracticeVivaQuestionOut(**data))
