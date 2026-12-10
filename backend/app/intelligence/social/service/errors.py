"""Errors of the social module."""

from app.ai.errors import AiError


class SocialNotFoundError(AiError):
    code = "RESOURCE_NOT_FOUND"
    http_status = 404
    user_message = "Not found."


class SocialLimitError(AiError):
    code = "SOCIAL_LIMIT"
    http_status = 409
    user_message = "That is not possible right now."


class SocialInvalidError(AiError):
    code = "SOCIAL_INVALID"
    http_status = 422
    user_message = "That request is not valid."
