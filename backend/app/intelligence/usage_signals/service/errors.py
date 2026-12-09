"""Errors of the usage_signals module: fixed code, status and message, never any content."""

from __future__ import annotations

from app.ai.errors import AiError


class UsageEventInvalidError(AiError):
    code = "USAGE_EVENT_INVALID"
    http_status = 422
    user_message = "That usage event is not allowed."


class UsageEventsRateLimitedError(AiError):
    code = "USAGE_EVENTS_RATE_LIMITED"
    http_status = 429
    user_message = "Too many usage events. Try again shortly."
