"""B3: root-cause diagnosis. Owner-scoped, read-only, off with the flag."""

import uuid
from datetime import UTC, datetime, timedelta

from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from tests.learner_lab_helpers import make_learner, make_world

NOW = datetime.now(UTC)


def url(subject_id: uuid.UUID, concept_id: uuid.UUID) -> str:
    return f"/api/v1/intelligence/learner_lab/subjects/{subject_id}/concepts/{concept_id}/diagnosis"


async def test_flag_off_is_404(client: AsyncClient, db_session: AsyncSession) -> None:
    user, auth = await make_learner(db_session, "diag-off@example.com")
    world = await make_world(db_session, user, ["A"])
    assert (await client.get(url(world.subject_id, world.ids["A"]), **auth)).status_code == 404


async def test_the_weak_prerequisite_is_the_top_suspect(
    client: AsyncClient, db_session: AsyncSession, lab_on: None
) -> None:
    user, auth = await make_learner(db_session, "diag@example.com")
    world = await make_world(
        db_session,
        user,
        ["Fractions", "Ratios", "Percent", "Unrelated"],
        edges=[
            ("Fractions", "Ratios", "PREREQUISITE_OF", 0.9),
            ("Ratios", "Percent", "PREREQUISITE_OF", 0.9),
        ],
        states={
            "Fractions": (0.2, 0.8, 8, NOW - timedelta(days=20)),
            "Ratios": (0.9, 0.9, 10, NOW - timedelta(days=1)),
            "Percent": (0.3, 0.7, 6, NOW),
            "Unrelated": (0.1, 0.9, 9, NOW),
        },
    )
    resp = await client.get(url(world.subject_id, world.ids["Percent"]), **auth)
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert data["name"] == "Percent"
    assert "not a verdict" in data["note"]
    suspects = data["suspects"]
    assert suspects and suspects[0]["name"] == "Fractions"
    assert suspects[0]["path"] == ["Fractions", "Ratios", "Percent"]
    assert "Unrelated" not in [s["name"] for s in suspects]
    assert "Ratios" not in [s["name"] for s in suspects]  # fine mastery is not a suspect


async def test_no_prerequisites_means_no_suspects(
    client: AsyncClient, db_session: AsyncSession, lab_on: None
) -> None:
    user, auth = await make_learner(db_session, "diag-none@example.com")
    world = await make_world(db_session, user, ["Alone"])
    resp = await client.get(url(world.subject_id, world.ids["Alone"]), **auth)
    assert resp.json()["data"]["suspects"] == []


async def test_foreign_or_unknown_ids_are_404(
    client: AsyncClient, db_session: AsyncSession, lab_on: None
) -> None:
    alice_user, alice = await make_learner(db_session, "diag-alice@example.com")
    bob_user, _ = await make_learner(db_session, "diag-bob@example.com")
    mine = await make_world(db_session, alice_user, ["Mine"])
    bobs = await make_world(db_session, bob_user, ["Secret"])
    cases = [
        url(bobs.subject_id, bobs.ids["Secret"]),  # someone else's subject and concept
        url(mine.subject_id, bobs.ids["Secret"]),  # my subject, their concept
        url(mine.subject_id, uuid.uuid4()),  # made up
    ]
    for path in cases:
        resp = await client.get(path, **alice)
        assert resp.status_code == 404
        assert "Secret" not in resp.text
