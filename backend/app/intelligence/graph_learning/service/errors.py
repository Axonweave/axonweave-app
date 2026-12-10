"""Errors of the graph_learning module."""

from app.ai.errors import AiError


class GraphNotFoundError(AiError):
    code = "RESOURCE_NOT_FOUND"
    http_status = 404
    user_message = "That concept or link was not found."


class GraphInvalidError(AiError):
    code = "GRAPH_LINK_INVALID"
    http_status = 422
    user_message = "That link cannot be saved."
