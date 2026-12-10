"""social endpoints, under /api/v1/intelligence/social, each behind its own flag."""

import uuid

from fastapi import APIRouter, Depends

from app.core.dependencies import ActiveUser, DbSession
from app.intelligence.flags import require_flag
from app.intelligence.social.api.schemas import (
    SocialRoomCreateIn,
    SocialRoomJoinIn,
    SocialRoomListResponse,
    SocialRoomOut,
    SocialRoomResponse,
)
from app.intelligence.social.service import rooms

router = APIRouter(prefix="/social", tags=["social"])
_rooms = [Depends(require_flag("social.rooms"))]


@router.get("/rooms", response_model=SocialRoomListResponse, dependencies=_rooms)
async def get_rooms(current_user: ActiveUser, db: DbSession) -> SocialRoomListResponse:
    """The learner's rooms with how many people are studying now (never who)."""
    return SocialRoomListResponse(
        data=[SocialRoomOut(**r) for r in await rooms.mine(db, current_user.id)]
    )


@router.post("/rooms", response_model=SocialRoomResponse, dependencies=_rooms)
async def post_room(
    body: SocialRoomCreateIn, current_user: ActiveUser, db: DbSession
) -> SocialRoomResponse:
    """Make a room. The invite token is returned once; only its hash is stored."""
    return SocialRoomResponse(
        data=SocialRoomOut(**await rooms.create(db, current_user.id, body.name))
    )


@router.post("/rooms/join", response_model=SocialRoomResponse, dependencies=_rooms)
async def post_join(
    body: SocialRoomJoinIn, current_user: ActiveUser, db: DbSession
) -> SocialRoomResponse:
    """Join with an invite token. A wrong, revoked or closed link is 404."""
    return SocialRoomResponse(
        data=SocialRoomOut(**await rooms.join(db, current_user.id, body.token))
    )


@router.post("/rooms/{room_id}/heartbeat", response_model=SocialRoomResponse, dependencies=_rooms)
async def post_heartbeat(
    room_id: uuid.UUID, current_user: ActiveUser, db: DbSession
) -> SocialRoomResponse:
    """ "I am studying now" (404 if the learner is not in the room)."""
    return SocialRoomResponse(
        data=SocialRoomOut(**await rooms.heartbeat(db, current_user.id, room_id))
    )


@router.post("/rooms/{room_id}/leave", response_model=SocialRoomListResponse, dependencies=_rooms)
async def post_leave(
    room_id: uuid.UUID, current_user: ActiveUser, db: DbSession
) -> SocialRoomListResponse:
    """Leave a room at any time (the owner leaving ends it)."""
    await rooms.leave(db, current_user.id, room_id)
    return SocialRoomListResponse(
        data=[SocialRoomOut(**r) for r in await rooms.mine(db, current_user.id)]
    )


@router.post("/rooms/{room_id}/revoke", response_model=SocialRoomListResponse, dependencies=_rooms)
async def post_revoke(
    room_id: uuid.UUID, current_user: ActiveUser, db: DbSession
) -> SocialRoomListResponse:
    """The owner ends the room: the invite stops working and everyone is removed."""
    await rooms.revoke(db, current_user.id, room_id)
    return SocialRoomListResponse(
        data=[SocialRoomOut(**r) for r in await rooms.mine(db, current_user.id)]
    )
