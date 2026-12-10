"""Friend challenges: make one from a subject, open it with a token, answer, see scores."""

from __future__ import annotations

import uuid
from datetime import timedelta
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import generate_token, hash_token
from app.intelligence.shared.clock import now_utc
from app.intelligence.social.core.challenges import Params, pick, public, score, snapshot
from app.intelligence.social.data.challenges import ChallengeRepository
from app.intelligence.social.data.models import FriendChallenge, FriendChallengeResult
from app.intelligence.social.service.errors import (
    SocialInvalidError,
    SocialLimitError,
    SocialNotFoundError,
)

P = Params()


async def _mine_view(repo: ChallengeRepository, row: FriendChallenge) -> dict[str, Any]:
    scores = await repo.scores(row.id)
    return {
        "id": row.id,
        "created_at": row.created_at,
        "expires_at": row.expires_at,
        "questions": len(row.questions),
        "scores": [{"correct": c, "total": t} for c, t in scores],
        "token": None,
    }


async def mine(db: AsyncSession, user_id: uuid.UUID) -> list[dict[str, Any]]:
    repo = ChallengeRepository(db)
    return [await _mine_view(repo, r) for r in await repo.mine(user_id)]


async def create(db: AsyncSession, user_id: uuid.UUID, subject_id: uuid.UUID) -> dict[str, Any]:
    repo = ChallengeRepository(db)
    if not await repo.owns_subject(user_id, subject_id):
        raise SocialNotFoundError
    now = now_utc()
    if await repo.open_count(user_id, now) >= P.max_open:
        raise SocialLimitError
    chosen = pick(
        await repo.candidates(user_id, subject_id), f"{user_id}:{subject_id}:{now.isoformat()}", P
    )
    if not chosen:
        raise SocialInvalidError  # fewer than three suitable questions in this subject
    token = generate_token()
    row = FriendChallenge(
        owner_id=user_id,
        token_hash=hash_token(token),
        questions=snapshot(chosen, P),
        created_at=now,
        expires_at=now + timedelta(days=P.expires_days),
    )
    repo.add(row)
    await db.commit()
    view = await _mine_view(repo, row)
    view["token"] = token  # shown once
    return view


async def revoke(db: AsyncSession, user_id: uuid.UUID, challenge_id: uuid.UUID) -> None:
    repo = ChallengeRepository(db)
    row = await repo.owned(user_id, challenge_id)
    if row is None:
        raise SocialNotFoundError
    row.revoked_at = now_utc()
    await db.commit()


async def open_challenge(db: AsyncSession, user_id: uuid.UUID, token: str) -> dict[str, Any]:
    """The questions, without the key, for a friend holding the token. Wrong, expired and revoked
    tokens are all 404."""
    repo = ChallengeRepository(db)
    row = await repo.by_token(hash_token(token), now_utc())
    if row is None:
        raise SocialNotFoundError
    done = await repo.result(user_id, row.id)
    return {
        "id": row.id,
        "questions": public(row.questions),
        "already_answered": done is not None,
        "result": None if done is None else {"correct": done.correct, "total": done.total},
    }


async def answer(
    db: AsyncSession, user_id: uuid.UUID, challenge_id: uuid.UUID, answers: list[str | None]
) -> dict[str, Any]:
    repo = ChallengeRepository(db)
    row = await repo.by_id_open(challenge_id, now_utc())
    if row is None or row.owner_id == user_id:
        raise SocialNotFoundError
    if len(answers) != len(row.questions):
        raise SocialInvalidError
    if await repo.result(user_id, row.id) is not None:
        raise SocialLimitError  # one attempt each
    correct = score(row.questions, answers)
    repo.add(
        FriendChallengeResult(
            challenge_id=row.id,
            user_id=user_id,
            correct=correct,
            total=len(row.questions),
            taken_at=now_utc(),
        )
    )
    await db.commit()
    return {
        "correct": correct,
        "total": len(row.questions),
        "key": [q["correct"] for q in row.questions],
    }
