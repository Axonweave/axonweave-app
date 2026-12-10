"""B5: hint policy ("try first"). A pure decision; exam mode and demands are respected."""

import uuid
from datetime import UTC, datetime

from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from tests.learner_lab_helpers import make_learner, make_world

PATH = "/api/v1/intelligence/learner_lab/hint-policy"
NOW = datetime.now(UTC)


async def ask(client: AsyncClient, auth: dict[str, object], **body: object):  # type: ignore[no-untyped-def]
    return await client.post(PATH, json=body, **auth)


async def test_flag_off_is_404(client: AsyncClient, db_session: AsyncSession) -> None:
    _, auth = await make_learner(db_session, "hint-off@example.com")
    assert (await ask(client, auth)).status_code == 404


async def test_a_new_question_starts_with_try_it_first(
    client: AsyncClient, db_session: AsyncSession, lab_on: None
) -> None:
    _, auth = await make_learner(db_session, "hint-new@example.com")
    data = (await ask(client, auth)).json()["data"]
    assert data["level_name"] == "ask_to_try" and data["level"] == 0
    assert data["instruction"] and data["allow_skip"] is True


async def test_help_climbs_one_level_per_failed_attempt(
    client: AsyncClient, db_session: AsyncSession, lab_on: None
) -> None:
    _, auth = await make_learner(db_session, "hint-climb@example.com")
    levels = []
    for attempts in (0, 1, 2, 3):
        body = {"attempts_this_question": attempts, "hints_already": max(0, attempts - 1)}
        levels.append((await ask(client, auth, **body)).json()["data"]["level"])
    assert levels == sorted(levels) and levels[-1] > levels[0]
    assert max(levels) <= 3  # never jumps to the full answer by failing alone


async def test_exam_mode_never_goes_past_a_nudge(
    client: AsyncClient, db_session: AsyncSession, lab_on: None
) -> None:
    _, auth = await make_learner(db_session, "hint-exam@example.com")
    data = (
        await ask(
            client,
            auth,
            is_exam_mode=True,
            attempts_this_question=5,
            hints_already=4,
            learner_asked_for_answer=True,
        )
    ).json()["data"]
    assert data["level_name"] == "nudge"
    assert "exam" in data["reason"]


async def test_a_demand_after_enough_hints_gets_the_answer(
    client: AsyncClient, db_session: AsyncSession, lab_on: None
) -> None:
    _, auth = await make_learner(db_session, "hint-demand@example.com")
    data = (
        await ask(
            client, auth, learner_asked_for_answer=True, hints_already=4, attempts_this_question=3
        )
    ).json()["data"]
    assert data["level_name"] == "full_answer"


async def test_a_weak_concept_makes_the_doubt_popup_start_higher(
    client: AsyncClient, db_session: AsyncSession, lab_on: None
) -> None:
    user, auth = await make_learner(db_session, "hint-weak@example.com")
    world = await make_world(
        db_session,
        user,
        ["Weak", "Strong"],
        states={"Weak": (0.1, 0.9, 10, NOW), "Strong": (0.95, 0.9, 10, NOW)},
    )
    weak = (await ask(client, auth, concept_id=str(world.ids["Weak"]), is_doubt_popup=True)).json()[
        "data"
    ]
    strong = (
        await ask(client, auth, concept_id=str(world.ids["Strong"]), is_doubt_popup=True)
    ).json()["data"]
    assert weak["level"] > strong["level"]


async def test_someone_elses_or_unknown_concept_is_404(
    client: AsyncClient, db_session: AsyncSession, lab_on: None
) -> None:
    _, alice = await make_learner(db_session, "hint-alice@example.com")
    bob_user, _ = await make_learner(db_session, "hint-bob@example.com")
    bobs = await make_world(db_session, bob_user, ["Secret"])
    for concept in (bobs.ids["Secret"], uuid.uuid4()):
        resp = await ask(client, alice, concept_id=str(concept))
        assert resp.status_code == 404 and "Secret" not in resp.text


async def test_input_is_validated(
    client: AsyncClient, db_session: AsyncSession, lab_on: None
) -> None:
    _, auth = await make_learner(db_session, "hint-bad@example.com")
    for body in (
        {"attempts_this_question": -1},
        {"hints_already": 99},
        {"seconds_since_question": -3},
        {"x": 1},
    ):
        assert (await ask(client, auth, **body)).status_code == 422
