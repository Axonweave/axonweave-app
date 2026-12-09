"""Errors of the learner_model module: fixed code, status and message."""

from __future__ import annotations

from app.ai.errors import AiError


class OnboardingInvalidError(AiError):
    code = "ONBOARDING_INVALID"
    http_status = 422
    user_message = "Those answers are not valid."
