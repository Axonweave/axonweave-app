"""Errors of the practice module."""

from app.ai.errors import AiError


class PracticeNotFoundError(AiError):
    code = "RESOURCE_NOT_FOUND"
    http_status = 404
    user_message = "Not found."
