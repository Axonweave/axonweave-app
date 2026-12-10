"""Share a read-only snapshot of a revision map through an expiring, revocable link."""

from __future__ import annotations

import uuid
from datetime import timedelta
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import generate_token, hash_token
from app.intelligence.shared.clock import now_utc
from app.intelligence.social.core.shared_maps import (
    Link,
    Note,
    Params,
    Topic,
    build,
    clamp_days,
    is_valid,
)
from app.intelligence.social.data.models import SharedMap
from app.intelligence.social.service.errors import (
    SocialInvalidError,
    SocialLimitError,
    SocialNotFoundError,
)
from app.repositories.revision_studio_repository import RevisionStudioRepository

P = Params()


def _view(row: SharedMap, token: str | None = None) -> dict[str, Any]:
    return {
        "id": row.id,
        "name": row.snapshot.get("name", ""),
        "includes_notes": row.includes_notes,
        "created_at": row.created_at,
        "expires_at": row.expires_at,
        "token": token,
    }


async def mine(db: AsyncSession, user_id: uuid.UUID) -> list[dict[str, Any]]:
    rows = await db.execute(
        select(SharedMap)
        .where(SharedMap.owner_id == user_id, SharedMap.revoked_at.is_(None))
        .order_by(SharedMap.created_at.desc())
        .limit(20)
    )
    return [_view(r) for r in rows.scalars().all()]


async def create(
    db: AsyncSession,
    user_id: uuid.UUID,
    subject_id: uuid.UUID,
    include_notes: bool,
    days: int | None,
) -> dict[str, Any]:
    repo = RevisionStudioRepository(db)
    subject = await repo.owned_subject(user_id, subject_id)
    if subject is None:
        raise SocialNotFoundError
    now = now_utc()
    open_count = len(
        (
            await db.execute(
                select(SharedMap.id).where(
                    SharedMap.owner_id == user_id,
                    SharedMap.revoked_at.is_(None),
                    SharedMap.expires_at > now,
                )
            )
        ).all()
    )
    if open_count >= P.max_open:
        raise SocialLimitError
    topics = await repo.topics(user_id, subject_id)
    if not topics:
        raise SocialInvalidError  # nothing to share yet
    notes = await repo.notes(user_id, [t.id for t in topics])
    edge_rows = await repo.edges(user_id, [n.concept_id for n in notes])
    note_of = {n.concept_id: str(n.id) for n in notes}
    snapshot = build(
        subject[1],
        [Topic(str(t.id), t.title, t.layout_override or t.layout_type) for t in topics],
        [Note(str(n.id), str(n.topic_id), n.title, n.body) for n in notes],
        [
            Link(note_of[e.source_node_id], note_of[e.target_node_id], e.relationship_type)
            for e, _ in edge_rows
            if e.source_node_id in note_of and e.target_node_id in note_of
        ],
        include_notes,
        P,
    )
    token = generate_token()
    row = SharedMap(
        owner_id=user_id,
        token_hash=hash_token(token),
        snapshot=snapshot,
        includes_notes=include_notes,
        created_at=now,
        expires_at=now + timedelta(days=clamp_days(days, P)),
    )
    db.add(row)
    await db.commit()
    return _view(row, token)


async def revoke(db: AsyncSession, user_id: uuid.UUID, map_id: uuid.UUID) -> None:
    row = (
        await db.execute(
            select(SharedMap).where(SharedMap.id == map_id, SharedMap.owner_id == user_id)
        )
    ).scalar_one_or_none()
    if row is None:
        raise SocialNotFoundError
    row.revoked_at = now_utc()
    await db.commit()


async def view(db: AsyncSession, token: str) -> dict[str, Any]:
    """The snapshot for whoever holds a valid token. Wrong, expired and revoked are all 404."""
    row = (
        await db.execute(
            select(SharedMap).where(
                SharedMap.token_hash == hash_token(token),
                SharedMap.revoked_at.is_(None),
                SharedMap.expires_at > now_utc(),
            )
        )
    ).scalar_one_or_none()
    if row is None or not is_valid(row.snapshot):
        raise SocialNotFoundError
    return {**row.snapshot, "expires_at": row.expires_at}
