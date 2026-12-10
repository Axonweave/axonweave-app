"""Rooms and members. Every read is scoped to a member of the room (or the invite hash)."""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import delete, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.intelligence.social.data.models import StudyRoom, StudyRoomMember


class RoomRepository:
    def __init__(self, db: AsyncSession) -> None:
        self._db = db

    async def by_invite(self, invite_hash: str) -> StudyRoom | None:
        return (
            await self._db.execute(
                select(StudyRoom).where(
                    StudyRoom.invite_hash == invite_hash, StudyRoom.closed_at.is_(None)
                )
            )
        ).scalar_one_or_none()

    async def mine(self, user_id: uuid.UUID) -> list[tuple[StudyRoom, str]]:
        rows = await self._db.execute(
            select(StudyRoom, StudyRoomMember.role)
            .join(StudyRoomMember, StudyRoomMember.room_id == StudyRoom.id)
            .where(StudyRoomMember.user_id == user_id, StudyRoom.closed_at.is_(None))
            .order_by(StudyRoom.created_at, StudyRoom.id)
        )
        return [(r, role) for r, role in rows.all()]  # noqa: C416

    async def member_row(self, user_id: uuid.UUID, room_id: uuid.UUID) -> StudyRoomMember | None:
        return (
            await self._db.execute(
                select(StudyRoomMember)
                .join(StudyRoom, StudyRoom.id == StudyRoomMember.room_id)
                .where(
                    StudyRoomMember.user_id == user_id,
                    StudyRoomMember.room_id == room_id,
                    StudyRoom.closed_at.is_(None),
                )
            )
        ).scalar_one_or_none()

    async def room(self, room_id: uuid.UUID) -> StudyRoom | None:
        return (
            await self._db.execute(select(StudyRoom).where(StudyRoom.id == room_id))
        ).scalar_one_or_none()

    async def owned_count(self, user_id: uuid.UUID) -> int:
        return int(
            (
                await self._db.execute(
                    select(func.count())
                    .select_from(StudyRoom)
                    .where(StudyRoom.owner_id == user_id, StudyRoom.closed_at.is_(None))
                )
            ).scalar_one()
        )

    async def member_count(self, room_id: uuid.UUID) -> int:
        return int(
            (
                await self._db.execute(
                    select(func.count())
                    .select_from(StudyRoomMember)
                    .where(StudyRoomMember.room_id == room_id)
                )
            ).scalar_one()
        )

    async def last_seen(self, room_id: uuid.UUID) -> list[datetime | None]:
        rows = await self._db.execute(
            select(StudyRoomMember.last_seen_at).where(StudyRoomMember.room_id == room_id)
        )
        return [t for (t,) in rows.all()]

    def add_room(self, room: StudyRoom) -> None:
        self._db.add(room)

    def add_member(self, member: StudyRoomMember) -> None:
        self._db.add(member)

    async def remove_member(self, user_id: uuid.UUID, room_id: uuid.UUID) -> None:
        await self._db.execute(
            delete(StudyRoomMember).where(
                StudyRoomMember.user_id == user_id, StudyRoomMember.room_id == room_id
            )
        )

    async def close(self, room_id: uuid.UUID, at: datetime) -> None:
        await self._db.execute(
            update(StudyRoom).where(StudyRoom.id == room_id).values(closed_at=at)
        )
        await self._db.execute(delete(StudyRoomMember).where(StudyRoomMember.room_id == room_id))
