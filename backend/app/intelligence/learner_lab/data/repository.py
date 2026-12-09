"""All database access for Learner Lab events and the study-tracking switch. Every query is scoped
by the owner; nothing is fetched by id alone."""

from __future__ import annotations

import uuid
from collections.abc import Sequence
from datetime import datetime
from typing import Any

from sqlalchemy import delete, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.intelligence.learner_lab.data.models import LearnerEvent
from app.models.knowledge import KnowledgeNode
from app.models.learner import LearnerConceptState
from app.models.quiz import QuizAttemptAnswer, QuizQuestion
from app.models.subject import Subject
from app.models.user_preferences import UserPreferences
from app.models.user_profile import UserProfile
from app.models.workspace import Workspace


class LearnerEventRepository:
    def __init__(self, db: AsyncSession) -> None:
        self._db = db

    # ownership ───────────────────────────────────────────────────────────────

    async def owns_subject(self, user_id: uuid.UUID, subject_id: uuid.UUID) -> bool:
        row = (
            await self._db.execute(
                select(Subject.id)
                .join(Workspace, Workspace.id == Subject.workspace_id)
                .where(Subject.id == subject_id, Workspace.user_id == user_id)
            )
        ).first()
        return row is not None

    async def owns_concept(self, user_id: uuid.UUID, concept_id: uuid.UUID) -> bool:
        row = (
            await self._db.execute(
                select(KnowledgeNode.id).where(
                    KnowledgeNode.id == concept_id, KnowledgeNode.user_id == user_id
                )
            )
        ).first()
        return row is not None

    # events ──────────────────────────────────────────────────────────────────

    async def add_many(self, rows: Sequence[dict[str, Any]]) -> int:
        self._db.add_all(LearnerEvent(**row) for row in rows)
        await self._db.flush()
        return len(rows)

    async def count(self, user_id: uuid.UUID) -> int:
        return int(
            (
                await self._db.execute(
                    select(func.count())
                    .select_from(LearnerEvent)
                    .where(LearnerEvent.user_id == user_id)
                )
            ).scalar_one()
        )

    async def load(self, user_id: uuid.UUID, since: datetime, limit: int) -> list[LearnerEvent]:
        """The newest `limit` events since `since`, returned oldest first."""
        rows = (
            (
                await self._db.execute(
                    select(LearnerEvent)
                    .where(LearnerEvent.user_id == user_id, LearnerEvent.created_at >= since)
                    .order_by(LearnerEvent.created_at.desc(), LearnerEvent.id)
                    .limit(limit)
                )
            )
            .scalars()
            .all()
        )
        return list(reversed(rows))

    async def delete_all(self, user_id: uuid.UUID) -> int:
        result = await self._db.execute(delete(LearnerEvent).where(LearnerEvent.user_id == user_id))
        return int(result.rowcount or 0)

    async def quiz_answers(
        self, user_id: uuid.UUID, attempt_id: uuid.UUID
    ) -> list[QuizAttemptAnswer]:
        """The graded per-question results of one of this user's attempts."""
        return list(
            (
                await self._db.execute(
                    select(QuizAttemptAnswer)
                    .where(
                        QuizAttemptAnswer.user_id == user_id,
                        QuizAttemptAnswer.attempt_id == attempt_id,
                        QuizAttemptAnswer.is_correct.is_not(None),
                    )
                    .order_by(QuizAttemptAnswer.question_id)
                )
            )
            .scalars()
            .all()
        )

    # the learner's switch ────────────────────────────────────────────────────

    async def tracking(self, user_id: uuid.UUID) -> tuple[bool, datetime | None]:
        row = (
            await self._db.execute(
                select(
                    UserPreferences.study_tracking_enabled,
                    UserPreferences.study_tracking_decided_at,
                ).where(UserPreferences.user_id == user_id)
            )
        ).first()
        return (False, None) if row is None else (bool(row[0]), row[1])

    async def set_tracking(self, user_id: uuid.UUID, enabled: bool, now: datetime) -> None:
        await self._db.execute(
            update(UserPreferences)
            .where(UserPreferences.user_id == user_id)
            .values(study_tracking_enabled=enabled, study_tracking_decided_at=now)
        )

    async def timezone(self, user_id: uuid.UUID) -> str:
        value = (
            await self._db.execute(
                select(UserProfile.timezone).where(UserProfile.user_id == user_id)
            )
        ).scalar_one_or_none()
        return value or "UTC"

    async def concept_mastery(
        self, user_id: uuid.UUID, concept_id: uuid.UUID
    ) -> tuple[float | None, float]:
        """(mastery, confidence) of one of this user's concepts; (None, 0) when not assessed yet."""
        row = (
            await self._db.execute(
                select(LearnerConceptState.mastery_estimate, LearnerConceptState.confidence).where(
                    LearnerConceptState.user_id == user_id,
                    LearnerConceptState.knowledge_node_id == concept_id,
                )
            )
        ).first()
        if row is None or row[0] is None:
            return None, 0.0
        return float(row[0]), float(row[1])

    async def graded_topic_answers(
        self, user_id: uuid.UUID, limit: int
    ) -> list[tuple[uuid.UUID, str, str, bool, datetime]]:
        """This user's auto-graded quiz answers on questions that have a topic, oldest first:
        (question id, topic, difficulty label, correct, answered at). Newest `limit` kept."""
        rows = (
            await self._db.execute(
                select(
                    QuizQuestion.id,
                    QuizQuestion.topic,
                    QuizQuestion.difficulty,
                    QuizAttemptAnswer.is_correct,
                    QuizAttemptAnswer.submitted_at,
                )
                .join(
                    QuizQuestion,
                    (QuizQuestion.id == QuizAttemptAnswer.question_id)
                    & (QuizQuestion.user_id == QuizAttemptAnswer.user_id),
                )
                .where(
                    QuizAttemptAnswer.user_id == user_id,
                    QuizAttemptAnswer.is_correct.is_not(None),
                    QuizQuestion.topic.is_not(None),
                )
                .order_by(QuizAttemptAnswer.submitted_at.desc(), QuizAttemptAnswer.id)
                .limit(limit)
            )
        ).all()
        return [(r[0], str(r[1]), str(r[2]), bool(r[3]), r[4]) for r in reversed(rows)]
