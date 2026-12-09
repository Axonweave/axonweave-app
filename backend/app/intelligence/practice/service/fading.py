"""A Revision Studio note with some words hidden, according to the learner's mastery of it."""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.intelligence.practice.core.fading import fade
from app.models.learner import LearnerConceptState
from app.repositories.revision_studio_repository import RevisionStudioRepository
from app.revision_studio.errors import StudioNoteNotFoundError


async def faded_note(
    db: AsyncSession, user_id: uuid.UUID, subject_id: uuid.UUID, note_id: uuid.UUID
) -> dict[str, Any]:
    found = await RevisionStudioRepository(db).note_with_topic(user_id, subject_id, note_id)
    if found is None:
        raise StudioNoteNotFoundError()
    note, _ = found
    mastery = (
        await db.execute(
            select(LearnerConceptState.mastery_estimate).where(
                LearnerConceptState.user_id == user_id,
                LearnerConceptState.knowledge_node_id == note.concept_id,
            )
        )
    ).scalar_one_or_none()
    value = None if mastery is None else float(mastery)
    segments = fade(note.body, value, salt=str(note.id))
    return {
        "mastery": value,
        "hidden_words": sum(1 for s in segments if s.hidden),
        "segments": [{"text": s.text, "hidden": s.hidden} for s in segments],
    }
