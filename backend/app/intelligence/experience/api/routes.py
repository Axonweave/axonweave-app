"""experience endpoints, under /api/v1/intelligence/experience, each behind its own flag."""

from fastapi import APIRouter, Depends, Query

from app.core.dependencies import ActiveUser, DbSession
from app.intelligence.experience.api.schemas import (
    ExperienceActionOut,
    ExperienceNextOut,
    ExperienceReportOut,
    ExperienceReportResponse,
    ExperienceReturnOut,
    ExperienceReturnResponse,
    ExperienceSessionOut,
    ExperienceSessionResponse,
    ExperienceStepOut,
    ExperienceSummaryOut,
    ExperienceTodayOut,
    ExperienceTodayResponse,
    ExperienceWarmupCardOut,
    ExperienceWarmupOut,
    ExperienceWarmupResponse,
    ExperienceWelcomeOut,
    ExperienceWelcomeResponse,
    ExperienceWinOut,
    ExperienceWinResponse,
    ExperienceWrapupOut,
    ExperienceWrapupResponse,
)
from app.intelligence.experience.service import (
    gentle_return,
    session,
    today,
    warmup,
    weekly_report,
    welcome,
    win_moments,
    wrapup,
)
from app.intelligence.flags import require_flag

router = APIRouter(prefix="/experience", tags=["experience"])


@router.get(
    "/today",
    response_model=ExperienceTodayResponse,
    dependencies=[Depends(require_flag("experience.today_screen"))],
)
async def get_today(current_user: ActiveUser, db: DbSession) -> ExperienceTodayResponse:
    """The best three next steps by value per minute, each with how long it takes and why."""
    data = await today.view(db, current_user)
    return ExperienceTodayResponse(
        data=ExperienceTodayOut(
            actions=[ExperienceActionOut(**a) for a in data["actions"]],
            exam_days=data["exam_days"],
            exam_subject=data["exam_subject"],
        )
    )


@router.get(
    "/welcome",
    response_model=ExperienceWelcomeResponse,
    dependencies=[Depends(require_flag("experience.welcome_card"))],
)
async def get_welcome(current_user: ActiveUser, db: DbSession) -> ExperienceWelcomeResponse:
    """The first card shown when the app opens, from the Today ranking and the last session."""
    return ExperienceWelcomeResponse(
        data=ExperienceWelcomeOut(**await welcome.view(db, current_user))
    )


@router.get(
    "/session",
    response_model=ExperienceSessionResponse,
    dependencies=[Depends(require_flag("experience.session_composer"))],
)
async def get_session(
    current_user: ActiveUser, db: DbSession, minutes: int = Query(default=25, ge=10, le=120)
) -> ExperienceSessionResponse:
    """A session for the minutes given: warm-up, practice, new material and a wrap-up."""
    data = await session.build(db, current_user, minutes)
    return ExperienceSessionResponse(
        data=ExperienceSessionOut(
            minutes=data["minutes"],
            asked=data["asked"],
            steps=[ExperienceStepOut(**s) for s in data["steps"]],
        )
    )


@router.get(
    "/warmup",
    response_model=ExperienceWarmupResponse,
    dependencies=[Depends(require_flag("experience.warmup"))],
)
async def get_warmup(current_user: ActiveUser, db: DbSession) -> ExperienceWarmupResponse:
    """Three cards from recent sessions that are most likely to have faded."""
    data = await warmup.view(db, current_user)
    return ExperienceWarmupResponse(
        data=ExperienceWarmupOut(cards=[ExperienceWarmupCardOut(**c) for c in data["cards"]])
    )


@router.get(
    "/wrapup",
    response_model=ExperienceWrapupResponse,
    dependencies=[Depends(require_flag("experience.session_wrapup"))],
)
async def get_wrapup(current_user: ActiveUser, db: DbSession) -> ExperienceWrapupResponse:
    """What the learner did in their latest session, the strongest moment, and the next step."""
    data = await wrapup.view(db, current_user)
    return ExperienceWrapupResponse(
        data=ExperienceWrapupOut(
            summary=ExperienceSummaryOut(**data["summary"]) if data["summary"] else None,
            next=ExperienceNextOut(**data["next"]) if data["next"] else None,
        )
    )


@router.post(
    "/win/check",
    response_model=ExperienceWinResponse,
    dependencies=[Depends(require_flag("experience.win_moments"))],
)
async def post_win_check(current_user: ActiveUser, db: DbSession) -> ExperienceWinResponse:
    """Look for a new mastery milestone; records it and returns at most one message a day."""
    return ExperienceWinResponse(
        data=ExperienceWinOut(**await win_moments.check(db, current_user.id))
    )


@router.get(
    "/gentle-return",
    response_model=ExperienceReturnResponse,
    dependencies=[Depends(require_flag("experience.gentle_return"))],
)
async def get_gentle_return(current_user: ActiveUser, db: DbSession) -> ExperienceReturnResponse:
    """After days away: the few overdue cards worth saving first, and a pace for the rest."""
    data = await gentle_return.view(db, current_user)
    return ExperienceReturnResponse(
        data=ExperienceReturnOut(
            **{**data, "cards": [ExperienceWarmupCardOut(**c) for c in data["cards"]]}
        )
    )


@router.get(
    "/weekly-report",
    response_model=ExperienceReportResponse,
    dependencies=[Depends(require_flag("experience.weekly_report"))],
)
async def get_weekly_report(current_user: ActiveUser, db: DbSession) -> ExperienceReportResponse:
    """This week against last week, for the learner alone, with one suggestion."""
    return ExperienceReportResponse(
        data=ExperienceReportOut(**await weekly_report.view(db, current_user.id))
    )
