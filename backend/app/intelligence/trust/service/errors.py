"""Errors of the trust module."""

from app.ai.errors import AiError


class ExperimentInvalidError(AiError):
    code = "EXPERIMENT_INVALID"
    http_status = 422
    user_message = "That experiment cannot be started."


class ExperimentUnavailableError(AiError):
    code = "EXPERIMENT_UNAVAILABLE"
    http_status = 409
    user_message = "An experiment needs the feature and study tracking to be on."
