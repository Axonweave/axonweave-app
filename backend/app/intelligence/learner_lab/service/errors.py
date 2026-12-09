"""Learner Lab errors: fixed code, status and message, never any content. A subject or concept that
is not the caller's is a plain 404 (it must not reveal that it exists)."""

from __future__ import annotations

from app.ai.errors import AiError


class LearnerLabError(AiError):
    """Base for Learner Lab errors."""


class LearnerLabDisabledError(LearnerLabError):
    code = "RESOURCE_NOT_FOUND"
    http_status = 404
    user_message = "Not found."


class LearnerEventTargetNotFoundError(LearnerLabError):
    code = "RESOURCE_NOT_FOUND"
    http_status = 404
    user_message = "Subject or concept not found."


class LearnerEventsRateLimitedError(LearnerLabError):
    code = "LEARNER_EVENTS_RATE_LIMITED"
    http_status = 429
    user_message = "Too many study events. Try again shortly."
