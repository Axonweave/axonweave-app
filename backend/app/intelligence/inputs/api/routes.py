"""inputs endpoints, under /api/v1/intelligence/inputs, each behind its own flag."""

from fastapi import APIRouter, Depends

from app.ai.orchestration.runtime import Runtime
from app.intelligence.flags import require_flag
from app.intelligence.inputs.api.schemas import InputsAvailabilityOut, InputsAvailabilityResponse
from app.intelligence.inputs.core.screenshot_doubt import Availability
from app.intelligence.inputs.service import availability

router = APIRouter(prefix="/inputs", tags=["inputs"])


def _out(a: Availability) -> InputsAvailabilityResponse:
    return InputsAvailabilityResponse(
        data=InputsAvailabilityOut(available=a.available, reason=a.reason)
    )


@router.get(
    "/screenshot-doubt",
    response_model=InputsAvailabilityResponse,
    dependencies=[Depends(require_flag("inputs.screenshot_doubt"))],
)
async def get_screenshot_doubt(runtime: Runtime) -> InputsAvailabilityResponse:
    """Whether a screenshot can be asked about with the AI provider in use."""
    return _out(availability.screenshot(runtime))


@router.get(
    "/handwritten-notes",
    response_model=InputsAvailabilityResponse,
    dependencies=[Depends(require_flag("inputs.handwritten_notes"))],
)
async def get_handwritten_notes(runtime: Runtime) -> InputsAvailabilityResponse:
    """Whether a photo of handwritten notes can be read with the AI provider in use."""
    return _out(availability.handwritten(runtime))


@router.get(
    "/lecture-audio",
    response_model=InputsAvailabilityResponse,
    dependencies=[Depends(require_flag("inputs.lecture_audio"))],
)
async def get_lecture_audio(runtime: Runtime) -> InputsAvailabilityResponse:
    """Whether a lecture recording can be turned into notes with the AI provider in use."""
    return _out(availability.audio(runtime))
