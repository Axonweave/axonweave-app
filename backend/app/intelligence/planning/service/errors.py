"""Errors of the planning module."""

from app.ai.errors import AiError


class CalendarInvalidError(AiError):
    code = "CALENDAR_INVALID"
    http_status = 422
    user_message = "That does not look like a calendar (.ics) file."
