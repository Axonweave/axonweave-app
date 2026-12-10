"""social endpoints, under /api/v1/intelligence/social, each behind its own flag."""

import uuid

from fastapi import APIRouter, Depends

from app.core.dependencies import ActiveUser, DbSession
from app.intelligence.flags import require_flag
from app.intelligence.social.api.schemas import (
    SocialAnswerIn,
    SocialAnswerOut,
    SocialAnswerResponse,
    SocialChallengeCreateIn,
    SocialChallengeListResponse,
    SocialChallengeOut,
    SocialChallengeResponse,
    SocialDigestListResponse,
    SocialDigestOut,
    SocialDigestResponse,
    SocialDigestViewOut,
    SocialDigestViewResponse,
    SocialMapCreateIn,
    SocialMapListResponse,
    SocialMapOut,
    SocialMapResponse,
    SocialMapSnapshotOut,
    SocialMapSnapshotResponse,
    SocialMapViewIn,
    SocialOpenIn,
    SocialOpenOut,
    SocialOpenResponse,
    SocialRoomCreateIn,
    SocialRoomJoinIn,
    SocialRoomListResponse,
    SocialRoomOut,
    SocialRoomResponse,
)
from app.intelligence.social.service import challenges, mentor_digest, rooms, shared_maps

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


_challenges = [Depends(require_flag("social.challenges"))]


@router.get("/challenges", response_model=SocialChallengeListResponse, dependencies=_challenges)
async def get_challenges(current_user: ActiveUser, db: DbSession) -> SocialChallengeListResponse:
    """The learner's own challenges with the scores friends got (scores only, no names)."""
    return SocialChallengeListResponse(
        data=[SocialChallengeOut(**c) for c in await challenges.mine(db, current_user.id)]
    )


@router.post("/challenges", response_model=SocialChallengeResponse, dependencies=_challenges)
async def post_challenge(
    body: SocialChallengeCreateIn, current_user: ActiveUser, db: DbSession
) -> SocialChallengeResponse:
    """Make a 3-question challenge from one of the learner's subjects. Only the questions, options
    and right answer are copied; the token is returned once."""
    data = await challenges.create(db, current_user.id, body.subject_id)
    return SocialChallengeResponse(data=SocialChallengeOut(**data))


@router.delete(
    "/challenges/{challenge_id}",
    response_model=SocialChallengeListResponse,
    dependencies=_challenges,
)
async def delete_challenge(
    challenge_id: uuid.UUID, current_user: ActiveUser, db: DbSession
) -> SocialChallengeListResponse:
    """Revoke a challenge: its link stops working."""
    await challenges.revoke(db, current_user.id, challenge_id)
    return SocialChallengeListResponse(
        data=[SocialChallengeOut(**c) for c in await challenges.mine(db, current_user.id)]
    )


@router.post("/challenges/open", response_model=SocialOpenResponse, dependencies=_challenges)
async def post_open(
    body: SocialOpenIn, current_user: ActiveUser, db: DbSession
) -> SocialOpenResponse:
    """The questions for a friend holding the token, without the answer key (404 if invalid)."""
    return SocialOpenResponse(
        data=SocialOpenOut(**await challenges.open_challenge(db, current_user.id, body.token))
    )


@router.post(
    "/challenges/{challenge_id}/answer",
    response_model=SocialAnswerResponse,
    dependencies=_challenges,
)
async def post_answer(
    challenge_id: uuid.UUID, body: SocialAnswerIn, current_user: ActiveUser, db: DbSession
) -> SocialAnswerResponse:
    """Score a friend's answers on the server. One attempt each; the key is shown afterwards."""
    data = await challenges.answer(db, current_user.id, challenge_id, body.answers)
    return SocialAnswerResponse(data=SocialAnswerOut(**data))


_maps = [Depends(require_flag("social.shared_maps"))]


@router.get("/maps", response_model=SocialMapListResponse, dependencies=_maps)
async def get_maps(current_user: ActiveUser, db: DbSession) -> SocialMapListResponse:
    """The learner's active share links."""
    return SocialMapListResponse(
        data=[SocialMapOut(**m) for m in await shared_maps.mine(db, current_user.id)]
    )


@router.post("/maps", response_model=SocialMapResponse, dependencies=_maps)
async def post_map(
    body: SocialMapCreateIn, current_user: ActiveUser, db: DbSession
) -> SocialMapResponse:
    """Share a read-only snapshot of a subject's revision map (titles and links; note text only
    if asked). The token is returned once and expires."""
    data = await shared_maps.create(
        db, current_user.id, body.subject_id, body.include_notes, body.days
    )
    return SocialMapResponse(data=SocialMapOut(**data))


@router.delete("/maps/{map_id}", response_model=SocialMapListResponse, dependencies=_maps)
async def delete_map(
    map_id: uuid.UUID, current_user: ActiveUser, db: DbSession
) -> SocialMapListResponse:
    """Revoke a share link."""
    await shared_maps.revoke(db, current_user.id, map_id)
    return SocialMapListResponse(
        data=[SocialMapOut(**m) for m in await shared_maps.mine(db, current_user.id)]
    )


@router.post("/maps/view", response_model=SocialMapSnapshotResponse, dependencies=_maps)
async def post_map_view(
    body: SocialMapViewIn, current_user: ActiveUser, db: DbSession
) -> SocialMapSnapshotResponse:
    """The shared snapshot for a signed-in holder of a valid token (404 otherwise)."""
    data = await shared_maps.view(db, body.token)
    return SocialMapSnapshotResponse(data=SocialMapSnapshotOut.model_validate(data))


_digest = [Depends(require_flag("social.mentor_digest"))]


@router.get("/mentor-digest", response_model=SocialDigestListResponse, dependencies=_digest)
async def get_digests(current_user: ActiveUser, db: DbSession) -> SocialDigestListResponse:
    """The learner's active mentor links."""
    return SocialDigestListResponse(
        data=[SocialDigestOut(**d) for d in await mentor_digest.mine(db, current_user.id)]
    )


@router.post("/mentor-digest", response_model=SocialDigestResponse, dependencies=_digest)
async def post_digest(current_user: ActiveUser, db: DbSession) -> SocialDigestResponse:
    """Share this week's doubts as titles and a status only (never text). The learner triggers it;
    the token is returned once and expires."""
    return SocialDigestResponse(
        data=SocialDigestOut(**await mentor_digest.create(db, current_user.id))
    )


@router.delete(
    "/mentor-digest/{digest_id}", response_model=SocialDigestListResponse, dependencies=_digest
)
async def delete_digest(
    digest_id: uuid.UUID, current_user: ActiveUser, db: DbSession
) -> SocialDigestListResponse:
    """Revoke a mentor link."""
    await mentor_digest.revoke(db, current_user.id, digest_id)
    return SocialDigestListResponse(
        data=[SocialDigestOut(**d) for d in await mentor_digest.mine(db, current_user.id)]
    )


@router.post("/mentor-digest/view", response_model=SocialDigestViewResponse, dependencies=_digest)
async def post_digest_view(
    body: SocialMapViewIn, current_user: ActiveUser, db: DbSession
) -> SocialDigestViewResponse:
    """The digest for a signed-in holder of a valid token (404 otherwise)."""
    data = await mentor_digest.view(db, body.token)
    return SocialDigestViewResponse(data=SocialDigestViewOut.model_validate(data))
