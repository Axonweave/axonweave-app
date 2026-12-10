"""B7 nudge preview, and the flashcard-review hook of B1, with real flashcards."""

from datetime import UTC, datetime, timedelta

from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.intelligence.learner_lab.data.models import LearnerEvent
from tests.retrieval.test_search import Actor
from tests.study.conftest import Harness
from tests.study.test_revision_api import MANY, deck, review_path, set_due, summary
from tests.test_closeout_users_config import _call


async def allow(client: AsyncClient, who: Actor) -> None:
    assert (
        await _call(
            client,
            who,
            "PUT",
            "/intelligence/learner_lab/settings",
            json={"tracking_enabled": True},
        )
    ).status_code == 200


async def preview(client: AsyncClient, who: Actor) -> dict:  # type: ignore[type-arg]
    resp = await _call(client, who, "GET", "/intelligence/learner_lab/nudge-preview")
    assert resp.status_code == 200, resp.text
    return resp.json()["data"]


async def test_flag_off_is_404(client: AsyncClient, alice: Actor) -> None:
    assert (
        await _call(client, alice, "GET", "/intelligence/learner_lab/nudge-preview")
    ).status_code == 404


async def test_nothing_due_means_no_nudge(client: AsyncClient, alice: Actor, lab_on: None) -> None:
    data = await preview(client, alice)
    assert data["sends_anything"] is False and data["would_send_now"] is False
    assert data["reason"] == "nothing is due" and data["due_cards"] == 0
    assert data["message"] is None


async def test_due_cards_without_a_study_habit_do_not_trigger_a_nudge(
    client: AsyncClient, study: Harness, alice: Actor, db_session: AsyncSession, lab_on: None
) -> None:
    ids = await deck(client, study, alice, db_session, MANY[:3])
    await summary(client, alice)  # creates the scheduling rows
    past = datetime.now(UTC) - timedelta(days=1)
    for card_id in ids:
        await set_due(card_id, past, state="review", stability=None, difficulty=None)
    data = await preview(client, alice)
    assert data["due_cards"] == 3
    assert data["would_send_now"] is False  # no recorded habit yet, so no clear window
    assert data["usual_window_start_hour"] is None
    assert data["sends_anything"] is False


async def test_a_flashcard_review_records_a_recall_event_with_consent(
    client: AsyncClient, study: Harness, alice: Actor, db_session: AsyncSession, lab_on: None
) -> None:
    ids = await deck(client, study, alice, db_session, MANY[:3])
    await allow(client, alice)
    user_id = alice.user.id
    resp = await _call(
        client,
        alice,
        "POST",
        review_path(ids[0]),
        json={"rating": "good", "idempotency_key": "lab-key-1", "response_time_ms": 2500},
    )
    assert resp.status_code in (200, 201), resp.text
    db_session.expire_all()
    rows = (
        (await db_session.execute(select(LearnerEvent).where(LearnerEvent.user_id == user_id)))
        .scalars()
        .all()
    )
    assert [(r.kind, r.source, r.correct, r.latency_ms) for r in rows] == [
        ("recall", "flashcard", True, 2500)
    ]
