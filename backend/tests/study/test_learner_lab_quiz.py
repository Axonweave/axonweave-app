"""Learner Lab with real quizzes: B1 records one `answer` event per graded question on submit,
and B6 rates a topic from the learner's own answers."""

from typing import Any

from httpx import AsyncClient
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.intelligence.learner_lab.data.models import LearnerEvent
from tests.retrieval.test_search import Actor
from tests.study.conftest import Harness
from tests.study.test_quiz import FILL, MC, MS, TF, get_quiz, make_quiz, start
from tests.test_closeout_users_config import _call

TOPIC = "Photosynthesis"
QUESTIONS = [{**x, "topic": TOPIC} for x in (MC, MS, TF, FILL)]


async def allow(client: AsyncClient, who: Actor) -> None:
    resp = await _call(
        client, who, "PUT", "/intelligence/learner_lab/settings", json={"tracking_enabled": True}
    )
    assert resp.status_code == 200, resp.text


async def take_quiz(
    client: AsyncClient, study: Harness, who: Actor, db: AsyncSession, *, all_right: bool
) -> None:
    _, quiz_id = await make_quiz(client, study, who, db, QUESTIONS)
    attempt = await start(client, who, quiz_id)
    by_type = {
        x["question_type"]: x["id"] for x in (await get_quiz(client, who, quiz_id))["questions"]
    }
    right: dict[str, Any] = {
        "multiple_choice": ["B"],
        "multiple_select": ["A", "C"],
        "true_false": ["true"],
        "fill_in_the_blank": "mitochondria",
    }
    wrong: dict[str, Any] = {
        "multiple_choice": ["A"],
        "multiple_select": ["B"],
        "true_false": ["false"],
        "fill_in_the_blank": "nucleus",
    }
    chosen = right if all_right else wrong
    saved = await _call(
        client,
        who,
        "PUT",
        f"/study/quizzes/{quiz_id}/attempts/{attempt['id']}/answers",
        json={"answers": [{"question_id": by_type[t], "answer": a} for t, a in chosen.items()]},
    )
    assert saved.status_code == 200, saved.text
    done = await _call(
        client, who, "POST", f"/study/quizzes/{quiz_id}/attempts/{attempt['id']}/submit", json={}
    )
    assert done.status_code == 200, done.text


async def events(db: AsyncSession, who: Actor) -> list[LearnerEvent]:
    user_id = who.user.id
    db.expire_all()
    return list(
        (await db.execute(select(LearnerEvent).where(LearnerEvent.user_id == user_id)))
        .scalars()
        .all()
    )


async def test_submitting_a_quiz_records_one_answer_per_graded_question(
    client: AsyncClient, study: Harness, alice: Actor, db_session: AsyncSession, lab_on: None
) -> None:
    await allow(client, alice)
    await take_quiz(client, study, alice, db_session, all_right=True)
    rows = await events(db_session, alice)
    assert len(rows) == 4
    assert {(r.kind, r.source, r.correct) for r in rows} == {("answer", "quiz", True)}


async def test_nothing_is_recorded_without_consent(
    client: AsyncClient, study: Harness, alice: Actor, db_session: AsyncSession, lab_on: None
) -> None:
    await take_quiz(client, study, alice, db_session, all_right=True)
    assert await events(db_session, alice) == []


async def test_nothing_is_recorded_while_the_lab_is_off(
    client: AsyncClient, study: Harness, alice: Actor, db_session: AsyncSession
) -> None:
    await take_quiz(client, study, alice, db_session, all_right=True)
    count = (await db_session.execute(select(func.count()).select_from(LearnerEvent))).scalar_one()
    assert count == 0


async def test_ability_is_off_without_the_flag_and_empty_without_answers(
    client: AsyncClient, alice: Actor, db_session: AsyncSession, lab_on: None
) -> None:
    data = (await _call(client, alice, "GET", "/intelligence/learner_lab/ability")).json()["data"]
    assert data["topics"] == [] and data["answers_used"] == 0 and data["baseline"] == 1000


async def test_ability_rises_with_right_answers_and_falls_with_wrong_ones(
    client: AsyncClient,
    study: Harness,
    alice: Actor,
    bob: Actor,
    db_session: AsyncSession,
    lab_on: None,
) -> None:
    await take_quiz(client, study, alice, db_session, all_right=True)
    await take_quiz(client, study, bob, db_session, all_right=False)
    mine = (await _call(client, alice, "GET", "/intelligence/learner_lab/ability")).json()["data"]
    theirs = (await _call(client, bob, "GET", "/intelligence/learner_lab/ability")).json()["data"]
    assert [t["topic"] for t in mine["topics"]] == [TOPIC]
    assert mine["topics"][0]["answers"] == 4 and mine["answers_used"] == 4
    assert mine["topics"][0]["rating"] > 1000 > theirs["topics"][0]["rating"]
    assert (
        mine["topics"][0]["chance_on_a_medium_question"]
        > theirs["topics"][0]["chance_on_a_medium_question"]
    )


async def test_ability_without_the_flag_is_404(client: AsyncClient, alice: Actor) -> None:
    assert (
        await _call(client, alice, "GET", "/intelligence/learner_lab/ability")
    ).status_code == 404
