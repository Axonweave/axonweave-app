"""Quiet study rooms: invite link, presence count, leave and revoke. No chat, no names."""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import generate_token, hash_token
from app.intelligence.shared.clock import now_utc
from app.intelligence.social.core.rooms import Params, clean_name, present_count
from app.intelligence.social.data.models import StudyRoom, StudyRoomMember
from app.intelligence.social.data.rooms import RoomRepository
from app.intelligence.social.service.errors import SocialLimitError, SocialNotFoundError

P = Params()


async def _summary(
    repo: RoomRepository, room: StudyRoom, role: str, token: str | None = None
) -> dict[str, Any]:
    return {
        "id": room.id,
        "name": room.name,
        "role": role,
        "members": await repo.member_count(room.id),
        "studying_now": present_count(await repo.last_seen(room.id), now_utc(), P),
        "invite_token": token,  # only on creation; it cannot be read again
    }


async def mine(db: AsyncSession, user_id: uuid.UUID) -> list[dict[str, Any]]:
    repo = RoomRepository(db)
    return [await _summary(repo, r, role) for r, role in await repo.mine(user_id)]


async def create(db: AsyncSession, user_id: uuid.UUID, name: str | None) -> dict[str, Any]:
    repo = RoomRepository(db)
    if await repo.owned_count(user_id) >= P.max_rooms_owned:
        raise SocialLimitError
    token = generate_token()
    now = now_utc()
    room = StudyRoom(
        owner_id=user_id,
        name=clean_name(name, P),
        invite_hash=hash_token(token),
        created_at=now,
    )
    repo.add_room(room)
    await db.flush()
    repo.add_member(
        StudyRoomMember(
            room_id=room.id, user_id=user_id, role="owner", joined_at=now, last_seen_at=now
        )
    )
    await db.commit()
    return await _summary(repo, room, "owner", token)


async def join(db: AsyncSession, user_id: uuid.UUID, token: str) -> dict[str, Any]:
    repo = RoomRepository(db)
    room = await repo.by_invite(hash_token(token))
    if room is None:
        raise SocialNotFoundError  # unknown, revoked and closed links look the same
    existing = await repo.member_row(user_id, room.id)
    if existing is None:
        if await repo.member_count(room.id) >= P.max_members:
            raise SocialLimitError
        repo.add_member(
            StudyRoomMember(
                room_id=room.id,
                user_id=user_id,
                role="member",
                joined_at=now_utc(),
                last_seen_at=None,
            )
        )
        await db.commit()
    return await _summary(repo, room, "owner" if room.owner_id == user_id else "member")


async def heartbeat(db: AsyncSession, user_id: uuid.UUID, room_id: uuid.UUID) -> dict[str, Any]:
    repo = RoomRepository(db)
    member = await repo.member_row(user_id, room_id)
    room = await repo.room(room_id)
    if member is None or room is None:
        raise SocialNotFoundError
    member.last_seen_at = now_utc()
    await db.commit()
    return await _summary(repo, room, member.role)


async def leave(db: AsyncSession, user_id: uuid.UUID, room_id: uuid.UUID) -> None:
    repo = RoomRepository(db)
    member = await repo.member_row(user_id, room_id)
    if member is None:
        raise SocialNotFoundError
    if member.role == "owner":
        await repo.close(room_id, now_utc())  # the owner leaving ends the room
    else:
        await repo.remove_member(user_id, room_id)
    await db.commit()


async def revoke(db: AsyncSession, user_id: uuid.UUID, room_id: uuid.UUID) -> None:
    """The owner ends the room: the invite stops working and everyone is removed."""
    repo = RoomRepository(db)
    member = await repo.member_row(user_id, room_id)
    if member is None or member.role != "owner":
        raise SocialNotFoundError
    await repo.close(room_id, now_utc())
    await db.commit()
