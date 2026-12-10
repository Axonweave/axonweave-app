"""A weekly list of the learner's doubts (titles and status only) to share with a mentor."""

from __future__ import annotations

import uuid
from collections import defaultdict
from datetime import timedelta
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import generate_token, hash_token
from app.intelligence.shared.clock import now_utc
from app.intelligence.social.core.mentor_digest import Params, build, status_for
from app.intelligence.social.data.models import MentorDigest
from app.intelligence.social.service.errors import SocialLimitError, SocialNotFoundError
from app.intelligence.tutor_policy.data.models import DoubtCheck
from app.intelligence.usage_signals.data.models import DoubtedPassage
from app.models.conversation import Conversation
from app.models.message import Message

P = Params()


def _view(row: MentorDigest, token: str | None = None) -> dict[str, Any]:
    return {
        "id": row.id,
        "created_at": row.created_at,
        "expires_at": row.expires_at,
        "open": row.digest.get("open", 0),
        "token": token,
    }


async def mine(db: AsyncSession, user_id: uuid.UUID) -> list[dict[str, Any]]:
    rows = await db.execute(
        select(MentorDigest)
        .where(MentorDigest.owner_id == user_id, MentorDigest.revoked_at.is_(None))
        .order_by(MentorDigest.created_at.desc())
        .limit(10)
    )
    return [_view(r) for r in rows.scalars().all()]


async def _doubts(db: AsyncSession, user_id: uuid.UUID) -> list[tuple[str | None, str]]:
    since = now_utc() - timedelta(days=P.window_days)
    rows = (
        await db.execute(
            select(DoubtedPassage.message_id, Conversation.title)
            .join(Message, Message.id == DoubtedPassage.message_id)
            .join(Conversation, Conversation.id == Message.conversation_id)
            .where(
                DoubtedPassage.user_id == user_id,
                Message.user_id == user_id,
                Conversation.user_id == user_id,
                DoubtedPassage.created_at >= since,
            )
        )
    ).all()
    checks: dict[uuid.UUID, list[bool | None]] = defaultdict(list)
    if rows:
        found = await db.execute(
            select(DoubtCheck.message_id, DoubtCheck.chosen_index, DoubtCheck.correct_index).where(
                DoubtCheck.user_id == user_id,
                DoubtCheck.message_id.in_({m for m, _ in rows}),
            )
        )
        for mid, chosen, correct in found.all():
            checks[mid].append(None if chosen is None else chosen == correct)
    return [(title, status_for(checks.get(mid, []))) for mid, title in rows]


async def create(db: AsyncSession, user_id: uuid.UUID) -> dict[str, Any]:
    now = now_utc()
    open_count = len(
        (
            await db.execute(
                select(MentorDigest.id).where(
                    MentorDigest.owner_id == user_id,
                    MentorDigest.revoked_at.is_(None),
                    MentorDigest.expires_at > now,
                )
            )
        ).all()
    )
    if open_count >= P.max_open:
        raise SocialLimitError
    token = generate_token()
    row = MentorDigest(
        owner_id=user_id,
        token_hash=hash_token(token),
        digest=build(await _doubts(db, user_id), P),
        created_at=now,
        expires_at=now + timedelta(days=P.default_days),
    )
    db.add(row)
    await db.commit()
    return _view(row, token)


async def revoke(db: AsyncSession, user_id: uuid.UUID, digest_id: uuid.UUID) -> None:
    row = (
        await db.execute(
            select(MentorDigest).where(
                MentorDigest.id == digest_id, MentorDigest.owner_id == user_id
            )
        )
    ).scalar_one_or_none()
    if row is None:
        raise SocialNotFoundError
    row.revoked_at = now_utc()
    await db.commit()


async def view(db: AsyncSession, token: str) -> dict[str, Any]:
    row = (
        await db.execute(
            select(MentorDigest).where(
                MentorDigest.token_hash == hash_token(token),
                MentorDigest.revoked_at.is_(None),
                MentorDigest.expires_at > now_utc(),
            )
        )
    ).scalar_one_or_none()
    if row is None:
        raise SocialNotFoundError
    return {**row.digest, "expires_at": row.expires_at}
