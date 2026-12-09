"""B4: revision plan within a time budget."""

import uuid
from datetime import UTC, datetime, timedelta

from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from tests.learner_lab_helpers import make_learner, make_world

NOW = datetime.now(UTC)


def url(subject_id: uuid.UUID, minutes: int | str | None = None) -> str:
    base = f"/api/v1/intelligence/learner_lab/subjects/{subject_id}/revision-plan"
    return base if minutes is None else f"{base}?minutes={minutes}"


async def test_flag_off_is_404(client: AsyncClient, db_session: AsyncSession) -> None:
    user, auth = await make_learner(db_session, "plan-off@example.com")
    world = await make_world(db_session, user, ["A"])
    assert (await client.get(url(world.subject_id), **auth)).status_code == 404


async def test_the_plan_fits_the_budget_and_skips_unpractised_concepts(
    client: AsyncClient, db_session: AsyncSession, lab_on: None
) -> None:
    user, auth = await make_learner(db_session, "plan@example.com")
    names = ["Base", "Mid", "Top", "Never"]
    world = await make_world(
        db_session,
        user,
        names,
        edges=[("Base", "Mid", "PREREQUISITE_OF", 0.9), ("Mid", "Top", "PREREQUISITE_OF", 0.9)],
        states={
            "Base": (0.9, 0.9, 10, NOW - timedelta(days=30)),
            "Mid": (0.8, 0.8, 8, NOW - timedelta(days=20)),
            "Top": (0.7, 0.7, 6, NOW - timedelta(days=2)),
        },
    )
    resp = await client.get(url(world.subject_id, 12), **auth)
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert data["budget_minutes"] == 12 and data["practised_concepts"] == 3
    assert 0 < data["total_minutes"] <= 12
    picked = [i["name"] for i in data["items"]]
    assert picked and "Never" not in picked
    assert sum(i["minutes"] for i in data["items"]) == data["total_minutes"]
    big = (await client.get(url(world.subject_id, 120), **auth)).json()["data"]
    assert len(big["items"]) == 3  # everything practised fits in two hours
    assert [i["name"] for i in big["items"]][0] == "Base"  # prerequisites first


async def test_nothing_practised_gives_an_empty_plan(
    client: AsyncClient, db_session: AsyncSession, lab_on: None
) -> None:
    user, auth = await make_learner(db_session, "plan-empty@example.com")
    world = await make_world(db_session, user, ["A", "B"])
    data = (await client.get(url(world.subject_id), **auth)).json()["data"]
    assert data["items"] == [] and data["total_minutes"] == 0


async def test_budget_is_validated(
    client: AsyncClient, db_session: AsyncSession, lab_on: None
) -> None:
    user, auth = await make_learner(db_session, "plan-bad@example.com")
    world = await make_world(db_session, user, ["A"])
    for bad in (0, 4, 241, "abc", -5):
        assert (await client.get(url(world.subject_id, bad), **auth)).status_code == 422


async def test_foreign_subject_is_404(
    client: AsyncClient, db_session: AsyncSession, lab_on: None
) -> None:
    _, alice = await make_learner(db_session, "plan-alice@example.com")
    bob_user, _ = await make_learner(db_session, "plan-bob@example.com")
    bobs = await make_world(db_session, bob_user, ["Secret"])
    for subject_id in (bobs.subject_id, uuid.uuid4()):
        resp = await client.get(url(subject_id), **alice)
        assert resp.status_code == 404 and "Secret" not in resp.text
