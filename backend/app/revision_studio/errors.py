"""Revision Studio errors: fixed code, status and message, never any content. A subject, topic or
note that is not the caller's is a plain 404 (it must not reveal that it exists)."""

from __future__ import annotations

from app.knowledge.errors import KnowledgeError


class StudioSubjectNotFoundError(KnowledgeError):
    code = "RESOURCE_NOT_FOUND"
    http_status = 404
    user_message = "Subject not found."


class StudioTopicNotFoundError(KnowledgeError):
    code = "RESOURCE_NOT_FOUND"
    http_status = 404
    user_message = "Topic not found."


class StudioNoteNotFoundError(KnowledgeError):
    code = "RESOURCE_NOT_FOUND"
    http_status = 404
    user_message = "Note not found."


class StudioRefreshRateLimitedError(KnowledgeError):
    code = "REVISION_STUDIO_RATE_LIMITED"
    http_status = 429
    user_message = "Too many refresh requests. Try again shortly."
