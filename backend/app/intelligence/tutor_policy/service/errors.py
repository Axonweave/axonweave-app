"""Errors of the tutor_policy module."""

from app.ai.errors import AiError


class TutorPolicyNotFoundError(AiError):
    code = "RESOURCE_NOT_FOUND"
    http_status = 404
    user_message = "Not found."


class TutorPolicyUnavailableError(AiError):
    code = "CHECK_UNAVAILABLE"
    http_status = 503
    user_message = "A check question is not available right now."


class TutorPolicyInvalidError(AiError):
    code = "TUTOR_POLICY_INVALID"
    http_status = 422
    user_message = "That choice is not valid."
