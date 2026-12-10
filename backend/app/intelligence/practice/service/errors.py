"""Errors of the practice module."""

from app.ai.errors import AiError


class PracticeNotFoundError(AiError):
    code = "RESOURCE_NOT_FOUND"
    http_status = 404
    user_message = "Not found."


class PracticeNotEligibleError(AiError):
    code = "NOT_ELIGIBLE"
    http_status = 409
    user_message = "This note has not been forgotten often enough for a rewrite."


class PracticeUnavailableError(AiError):
    code = "REWRITE_UNAVAILABLE"
    http_status = 503
    user_message = "A rewrite is not available right now."


class PracticeInvalidError(AiError):
    code = "PRACTICE_INVALID"
    http_status = 422
    user_message = "That choice is not valid."
