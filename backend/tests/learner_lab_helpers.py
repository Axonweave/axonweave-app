"""Shared builders for Learner Lab adapter tests: a learner with a subject, concepts, links and
concept states, plus the lab switch."""

import uuid
from datetime import UTC, datetime
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.knowledge import KnowledgeEdge, KnowledgeNode
from app.models.learner import LearnerConceptState
from app.models.subject import Subject
from app.models.user import User
from app.models.workspace import Workspace
from tests.conftest import _make_session, _make_user

Auth = dict[str, object]


async def make_learner(db: AsyncSession, email: str) -> tuple[User, Auth]:
    user = await _make_user(db, email=email)
    token, csrf = await _make_session(db, user)
    await db.commit()
    return user, {
        "cookies": {"aw_session": token, "csrf_token": csrf},
        "headers": {"X-CSRF-Token": csrf},
    }


class World:
    def __init__(self, user_id: uuid.UUID, workspace_id: uuid.UUID, subject_id: uuid.UUID) -> None:
        self.user_id = user_id
        self.workspace_id = workspace_id
        self.subject_id = subject_id
        self.ids: dict[str, uuid.UUID] = {}


async def make_world(
    db: AsyncSession,
    user: User,
    concepts: list[str],
    edges: list[tuple[str, str, str, float]] | None = None,
    states: dict[str, tuple[float, float, int, datetime | None]] | None = None,
) -> World:
    """`edges` are (from name, to name, relationship, confidence); `states` map a name to
    (mastery, confidence, evidence count, last evidence time)."""
    workspace = (
        (await db.execute(select(Workspace).where(Workspace.user_id == user.id))).scalars().first()
    )
    assert workspace is not None
    subject = Subject(workspace_id=workspace.id, name=f"Subject {uuid.uuid4().hex[:6]}")
    db.add(subject)
    await db.flush()
    world = World(user.id, workspace.id, subject.id)
    for name in concepts:
        node = KnowledgeNode(
            user_id=user.id,
            workspace_id=workspace.id,
            subject_id=subject.id,
            name=name,
            normalised_name=name.lower(),
            node_type="concept",
            origin="user",
        )
        db.add(node)
        await db.flush()
        world.ids[name] = node.id
    for source, target, relationship, confidence in edges or []:
        db.add(
            KnowledgeEdge(
                user_id=user.id,
                workspace_id=workspace.id,
                source_node_id=world.ids[source],
                target_node_id=world.ids[target],
                relationship_type=relationship,
                confidence=Decimal(str(confidence)),
                statement_kind="stated",
                origin="user",
            )
        )
    for name, (mastery, confidence, count, last) in (states or {}).items():
        db.add(
            LearnerConceptState(
                user_id=user.id,
                workspace_id=workspace.id,
                knowledge_node_id=world.ids[name],
                mastery_estimate=Decimal(str(mastery)),
                confidence=Decimal(str(confidence)),
                evidence_count=count,
                state="DEVELOPING",
                last_evidence_at=last or datetime.now(UTC),
                calculation_version="test",
                explanation={},
            )
        )
    await db.commit()
    return world
