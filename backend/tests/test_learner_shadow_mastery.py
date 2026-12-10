"""B2: shadow mastery. Read-only, owner-scoped, off with the flag."""

import uuid
from datetime import UTC, datetime

from httpx import AsyncClient
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.learner import LearnerConceptState
from tests.learner_lab_helpers import make_learner, make_world  # noqa: F401

NOW = datetime.now(UTC)


async def test_flag_off_is_404(client: AsyncClient, db_session: AsyncSession) -> None:
    user, auth = await make_learner(db_session, "shadow-off@example.com")
    world = await make_world(db_session, user, ["A"])
    resp = await client.get(
        f"/api/v1/intelligence/learner_lab/subjects/{world.subject_id}/mastery-shadow", **auth
    )
    assert resp.status_code == 404


async def test_prerequisite_lifts_a_thinly_evidenced_concept(
    client: AsyncClient, db_session: AsyncSession, lab_on: None
) -> None:
    user, auth = await make_learner(db_session, "shadow@example.com")
    world = await make_world(
        db_session,
        user,
        ["Fractions", "Algebra", "Untouched"],
        edges=[("Fractions", "Algebra", "PREREQUISITE_OF", 0.9)],
        states={"Fractions": (0.95, 0.9, 12, NOW), "Algebra": (0.5, 0.2, 1, NOW)},
    )
    resp = await client.get(
        f"/api/v1/intelligence/learner_lab/subjects/{world.subject_id}/mastery-shadow", **auth
    )
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert data["mode"] == "shadow" and data["concepts"] == 3
    rows = {r["name"]: r for r in data["rows"]}
    assert rows["Algebra"]["shadow_mastery"] > rows["Algebra"]["current_mastery"]
    assert rows["Algebra"]["prerequisite_lift"] > 0
    assert rows["Fractions"]["evidence_count"] == 12
    assert rows["Untouched"]["shadow_mastery"] == 0.5  # no evidence: stays at the prior


async def test_it_changes_nothing(
    client: AsyncClient, db_session: AsyncSession, lab_on: None
) -> None:
    user, auth = await make_learner(db_session, "shadow-ro@example.com")
    world = await make_world(
        db_session,
        user,
        ["A", "B"],
        edges=[("A", "B", "PREREQUISITE_OF", 0.9)],
        states={"A": (0.9, 0.9, 10, NOW), "B": (0.5, 0.1, 1, NOW)},
    )
    before = (
        (await db_session.execute(select(LearnerConceptState.mastery_estimate))).scalars().all()
    )
    await client.get(
        f"/api/v1/intelligence/learner_lab/subjects/{world.subject_id}/mastery-shadow", **auth
    )
    db_session.expire_all()
    after = (await db_session.execute(select(LearnerConceptState.mastery_estimate))).scalars().all()
    assert sorted(before) == sorted(after)
    count = (
        await db_session.execute(select(func.count()).select_from(LearnerConceptState))
    ).scalar_one()
    assert count == 2


async def test_someone_elses_or_missing_subject_is_404(
    client: AsyncClient, db_session: AsyncSession, lab_on: None
) -> None:
    _, alice = await make_learner(db_session, "shadow-alice@example.com")
    bob_user, _ = await make_learner(db_session, "shadow-bob@example.com")
    bobs = await make_world(db_session, bob_user, ["Secret"])
    for subject_id in (bobs.subject_id, uuid.uuid4()):
        resp = await client.get(
            f"/api/v1/intelligence/learner_lab/subjects/{subject_id}/mastery-shadow", **alice
        )
        assert resp.status_code == 404
        assert "Secret" not in resp.text
