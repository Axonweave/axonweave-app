"""Small response shapes shared by every intelligence module (the API envelope stays
`{"success": true, "data": ...}`)."""

from pydantic import BaseModel


class RecordedOut(BaseModel):
    recorded: int


class DeletedOut(BaseModel):
    deleted: int
