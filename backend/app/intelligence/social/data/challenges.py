"""Challenges and results. A friend reaches a challenge only through its token."""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.intelligence.social.core.challenges import Candidate, eligible
from app.intelligence.social.data.models import FriendChallenge, FriendChallengeResult
from app.models.quiz import Quiz, QuizQuestion
from app.models.study_material import StudyMaterial
from app.models.subject import Subject
from app.models.workspace import Workspace


class ChallengeRepository:
    def __init__(self, db: AsyncSession) -> None:
        self._db = db

    async def owns_subject(self, user_id: uuid.UUID, subject_id: uuid.UUID) -> bool:
        return (
            await self._db.execute(
                select(Subject.id)
                .join(Workspace, Workspace.id == Subject.workspace_id)
                .where(Subject.id == subject_id, Workspace.user_id == user_id)
            )
        ).first() is not None

    async def candidates(self, user_id: uuid.UUID, subject_id: uuid.UUID) -> list[Candidate]:
        rows = await self._db.execute(
            select(
                QuizQuestion.id,
                QuizQuestion.question,
                QuizQuestion.question_type,
                QuizQuestion.options,
                QuizQuestion.correct_answers,
            )
            .join(Quiz, Quiz.id == QuizQuestion.quiz_id)
            .join(StudyMaterial, StudyMaterial.id == Quiz.study_material_id)
            .where(
                QuizQuestion.user_id == user_id,
                Quiz.user_id == user_id,
                StudyMaterial.user_id == user_id,
                StudyMaterial.subject_id == subject_id,
            )
            .limit(300)
        )
        out: list[Candidate] = []
        for qid, text, qtype, options, correct in rows.all():
            if eligible(qtype, options, correct):
                out.append(
                    Candidate(
                        str(qid),
                        text,
                        tuple((str(o["id"]), str(o.get("text", ""))) for o in options),
                        correct[0],
                    )
                )
        return out

    async def open_count(self, user_id: uuid.UUID, now: datetime) -> int:
        return int(
            (
                await self._db.execute(
                    select(func.count())
                    .select_from(FriendChallenge)
                    .where(
                        FriendChallenge.owner_id == user_id,
                        FriendChallenge.revoked_at.is_(None),
                        FriendChallenge.expires_at > now,
                    )
                )
            ).scalar_one()
        )

    def add(self, row: FriendChallenge | FriendChallengeResult) -> None:
        self._db.add(row)

    async def by_token(self, token_hash: str, now: datetime) -> FriendChallenge | None:
        return (
            await self._db.execute(
                select(FriendChallenge).where(
                    FriendChallenge.token_hash == token_hash,
                    FriendChallenge.revoked_at.is_(None),
                    FriendChallenge.expires_at > now,
                )
            )
        ).scalar_one_or_none()

    async def by_id_open(self, challenge_id: uuid.UUID, now: datetime) -> FriendChallenge | None:
        return (
            await self._db.execute(
                select(FriendChallenge).where(
                    FriendChallenge.id == challenge_id,
                    FriendChallenge.revoked_at.is_(None),
                    FriendChallenge.expires_at > now,
                )
            )
        ).scalar_one_or_none()

    async def owned(self, user_id: uuid.UUID, challenge_id: uuid.UUID) -> FriendChallenge | None:
        return (
            await self._db.execute(
                select(FriendChallenge).where(
                    FriendChallenge.id == challenge_id, FriendChallenge.owner_id == user_id
                )
            )
        ).scalar_one_or_none()

    async def mine(self, user_id: uuid.UUID) -> list[FriendChallenge]:
        rows = await self._db.execute(
            select(FriendChallenge)
            .where(FriendChallenge.owner_id == user_id, FriendChallenge.revoked_at.is_(None))
            .order_by(FriendChallenge.created_at.desc())
            .limit(20)
        )
        return list(rows.scalars().all())

    async def scores(self, challenge_id: uuid.UUID) -> list[tuple[int, int]]:
        rows = await self._db.execute(
            select(FriendChallengeResult.correct, FriendChallengeResult.total)
            .where(FriendChallengeResult.challenge_id == challenge_id)
            .order_by(FriendChallengeResult.taken_at)
        )
        return [(c, t) for c, t in rows.all()]  # noqa: C416

    async def result(
        self, user_id: uuid.UUID, challenge_id: uuid.UUID
    ) -> FriendChallengeResult | None:
        return (
            await self._db.execute(
                select(FriendChallengeResult).where(
                    FriendChallengeResult.challenge_id == challenge_id,
                    FriendChallengeResult.user_id == user_id,
                )
            )
        ).scalar_one_or_none()
