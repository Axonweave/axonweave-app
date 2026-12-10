"""graph_learning endpoints, under /api/v1/intelligence/graph-learning, each behind its own flag."""

import uuid

from fastapi import APIRouter, Depends

from app.core.dependencies import ActiveUser, DbSession
from app.intelligence.flags import require_flag
from app.intelligence.graph_learning.api.schemas import (
    GraphChoiceIn,
    GraphLinksOut,
    GraphLinksResponse,
    GraphRelatedListOut,
    GraphRelatedOut,
    GraphRelatedResponse,
)
from app.intelligence.graph_learning.service import cross_subject, learner_graph

router = APIRouter(prefix="/graph-learning", tags=["graph-learning"])
_flag = [Depends(require_flag("graph_learning.learner_graph"))]


@router.get("/concepts/{concept_id}/links", response_model=GraphLinksResponse, dependencies=_flag)
async def get_links(
    concept_id: uuid.UUID, current_user: ActiveUser, db: DbSession
) -> GraphLinksResponse:
    """The links around a concept with the learner's own choices on top (404 if not theirs)."""
    data = await learner_graph.view(db, current_user.id, concept_id)
    return GraphLinksResponse(data=GraphLinksOut(**data))


@router.put("/concepts/{concept_id}/links", response_model=GraphLinksResponse, dependencies=_flag)
async def put_link(
    concept_id: uuid.UUID, body: GraphChoiceIn, current_user: ActiveUser, db: DbSession
) -> GraphLinksResponse:
    """Accept, reject or add a link, optionally with the learner's own wording. The shared
    extracted graph is never changed."""
    data = await learner_graph.choose(
        db,
        current_user.id,
        concept_id,
        body.other_id,
        body.relationship_type,
        body.outgoing,
        body.action,
        body.label,
    )
    return GraphLinksResponse(data=GraphLinksOut(**data))


@router.delete(
    "/concepts/{concept_id}/links/{choice_id}",
    response_model=GraphLinksResponse,
    dependencies=_flag,
)
async def delete_link_choice(
    concept_id: uuid.UUID, choice_id: uuid.UUID, current_user: ActiveUser, db: DbSession
) -> GraphLinksResponse:
    """Undo one of the learner's choices."""
    data = await learner_graph.undo(db, current_user.id, concept_id, choice_id)
    return GraphLinksResponse(data=GraphLinksOut(**data))


@router.get(
    "/concepts/{concept_id}/related",
    response_model=GraphRelatedResponse,
    dependencies=[Depends(require_flag("graph_learning.cross_subject"))],
)
async def get_related(
    concept_id: uuid.UUID, current_user: ActiveUser, db: DbSession
) -> GraphRelatedResponse:
    """Concepts of the learner's other subjects that look related (suggestions only; 404 if the
    concept is not theirs)."""
    data = await cross_subject.suggest(db, current_user.id, concept_id)
    return GraphRelatedResponse(
        data=GraphRelatedListOut(
            concept_id=data["concept_id"],
            suggestions=[GraphRelatedOut(**x) for x in data["suggestions"]],
        )
    )
