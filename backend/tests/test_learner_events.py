"""Learner Lab event log (Stage B1): flag, consent, owner scoping, delete, whitelist, rate limit,
and the rule that the pure lab never imports the app."""

import ast
import uuid
from pathlib import Path

from httpx import AsyncClient
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.intelligence.learner_lab.data.models import LearnerEvent
from app.intelligence.learner_lab.service.recorder import record_study_event
from app.intelligence.learner_lab.service.service import EVENTS_PER_MINUTE
from app.models.subject import Subject
from app.models.user import User
from app.models.workspace import Workspace
from tests.conftest import _make_session, _make_user

SESSION_MARK = {"kind": "session_start", "source": "tutor"}


async def _learner(db: AsyncSession, email: str) -> tuple[User, dict[str, object]]:
    user = await _make_user(db, email=email)
    token, csrf = await _make_session(db, user)
    await db.commit()
    return user, {
        "cookies": {"aw_session": token, "csrf_token": csrf},
        "headers": {"X-CSRF-Token": csrf},
    }


async def _count(db: AsyncSession, user_id: uuid.UUID | None = None) -> int:
    stmt = select(func.count()).select_from(LearnerEvent)
    if user_id is not None:
        stmt = stmt.where(LearnerEvent.user_id == user_id)
    return int((await db.execute(stmt)).scalar_one())


async def _allow(client: AsyncClient, auth: dict[str, object], enabled: bool = True) -> None:
    resp = await client.put(
        "/api/v1/intelligence/learner_lab/settings", json={"tracking_enabled": enabled}, **auth
    )
    assert resp.status_code == 200


async def _send(
    client: AsyncClient, auth: dict[str, object], *events: dict[str, object]
) -> "object":
    return await client.post(
        "/api/v1/intelligence/learner_lab/events/batch", json={"events": list(events)}, **auth
    )


class TestFlag:
    async def test_everything_but_the_availability_check_is_404_while_off(
        self, client: AsyncClient, db_session: AsyncSession
    ) -> None:
        _, auth = await _learner(db_session, "flag-off@example.com")
        settings = await client.get("/api/v1/intelligence/learner_lab/settings", **auth)
        assert settings.status_code == 200
        assert settings.json()["data"]["available"] is False
        assert (
            await client.put(
                "/api/v1/intelligence/learner_lab/settings", json={"tracking_enabled": True}, **auth
            )
        ).status_code == 404
        assert (await _send(client, auth, SESSION_MARK)).status_code == 404  # type: ignore[attr-defined]
        assert (
            await client.get("/api/v1/intelligence/learner_lab/profile", **auth)
        ).status_code == 404
        assert (
            await client.delete("/api/v1/intelligence/learner_lab/events", **auth)
        ).status_code == 404

    async def test_requires_a_session(self, client: AsyncClient, lab_on: None) -> None:
        assert (await client.get("/api/v1/intelligence/learner_lab/settings")).status_code == 401
        assert (await client.get("/api/v1/intelligence/learner_lab/profile")).status_code == 401


class TestConsent:
    async def test_nothing_is_recorded_until_the_learner_allows_it(
        self, client: AsyncClient, db_session: AsyncSession, lab_on: None
    ) -> None:
        user, auth = await _learner(db_session, "no-consent@example.com")
        view = (await client.get("/api/v1/intelligence/learner_lab/settings", **auth)).json()[
            "data"
        ]
        assert view == {
            "available": True,
            "tracking_enabled": False,
            "decided": False,
            "event_count": 0,
        }
        resp = await _send(client, auth, SESSION_MARK)
        assert resp.status_code == 200  # type: ignore[attr-defined]
        assert resp.json()["data"]["recorded"] == 0  # type: ignore[attr-defined]
        assert await _count(db_session, user.id) == 0

    async def test_allow_then_record_then_summarise(
        self, client: AsyncClient, db_session: AsyncSession, lab_on: None
    ) -> None:
        user, auth = await _learner(db_session, "consent@example.com")
        await _allow(client, auth)
        resp = await _send(
            client,
            auth,
            SESSION_MARK,
            {"kind": "revision_open", "source": "revision_studio"},
            {"kind": "session_end", "source": "tutor"},
        )
        assert resp.json()["data"]["recorded"] == 3  # type: ignore[attr-defined]
        view = (await client.get("/api/v1/intelligence/learner_lab/settings", **auth)).json()[
            "data"
        ]
        assert view["tracking_enabled"] is True and view["decided"] is True
        assert view["event_count"] == 3
        profile = (await client.get("/api/v1/intelligence/learner_lab/profile", **auth)).json()[
            "data"
        ]
        assert profile["event_count"] == 3
        assert "answers in about" in profile["summary"]
        assert await _count(db_session, user.id) == 3

    async def test_switching_off_stops_recording_but_keeps_the_decision(
        self, client: AsyncClient, db_session: AsyncSession, lab_on: None
    ) -> None:
        user, auth = await _learner(db_session, "switch-off@example.com")
        await _allow(client, auth)
        await _send(client, auth, SESSION_MARK)
        await _allow(client, auth, enabled=False)
        resp = await _send(client, auth, SESSION_MARK, SESSION_MARK)
        assert resp.json()["data"]["recorded"] == 0  # type: ignore[attr-defined]
        assert await _count(db_session, user.id) == 1
        view = (await client.get("/api/v1/intelligence/learner_lab/settings", **auth)).json()[
            "data"
        ]
        assert view["tracking_enabled"] is False and view["decided"] is True

    async def test_the_server_hook_records_nothing_when_off(
        self, db_session: AsyncSession, lab_on: None
    ) -> None:
        user, _ = await _learner(db_session, "hook-off@example.com")
        await record_study_event(
            db_session, user.id, kind="recall", source="flashcard", correct=True
        )
        assert await _count(db_session, user.id) == 0


class TestInput:
    async def test_the_browser_cannot_report_answers_or_recalls(
        self, client: AsyncClient, db_session: AsyncSession, lab_on: None
    ) -> None:
        _, auth = await _learner(db_session, "kinds@example.com")
        await _allow(client, auth)
        for kind in ("answer", "recall", "nonsense"):
            resp = await _send(client, auth, {"kind": kind, "source": "quiz"})
            assert resp.status_code == 422  # type: ignore[attr-defined]
        assert (
            await _send(client, auth, {"kind": "doubt", "source": "elsewhere"})
        ).status_code == 422  # type: ignore[attr-defined]

    async def test_free_text_and_extra_fields_are_refused(
        self, client: AsyncClient, db_session: AsyncSession, lab_on: None
    ) -> None:
        _, auth = await _learner(db_session, "text@example.com")
        await _allow(client, auth)
        resp = await _send(client, auth, {**SESSION_MARK, "text": "what is my answer"})
        assert resp.status_code == 422  # type: ignore[attr-defined]
        too_many = [SESSION_MARK] * 51
        assert (await _send(client, auth, *too_many)).status_code == 422  # type: ignore[attr-defined]

    async def test_rate_limited(
        self, client: AsyncClient, db_session: AsyncSession, lab_on: None
    ) -> None:
        _, auth = await _learner(db_session, "rate@example.com")
        await _allow(client, auth)
        limit = EVENTS_PER_MINUTE
        for _ in range(limit):
            assert (await _send(client, auth, SESSION_MARK)).status_code == 200  # type: ignore[attr-defined]
        resp = await _send(client, auth, SESSION_MARK)
        assert resp.status_code == 429  # type: ignore[attr-defined]


class TestOwnership:
    async def test_someone_elses_subject_is_a_404_and_nothing_is_stored(
        self, client: AsyncClient, db_session: AsyncSession, lab_on: None
    ) -> None:
        alice, alice_auth = await _learner(db_session, "alice-ev@example.com")
        bob, _ = await _learner(db_session, "bob-ev@example.com")
        workspace = (
            (await db_session.execute(select(Workspace).where(Workspace.user_id == bob.id)))
            .scalars()
            .first()
        )
        assert workspace is not None
        subject = Subject(workspace_id=workspace.id, name="Bob's subject")
        db_session.add(subject)
        await db_session.commit()

        await _allow(client, alice_auth)
        resp = await _send(client, alice_auth, {**SESSION_MARK, "subject_id": str(subject.id)})
        assert resp.status_code == 404  # type: ignore[attr-defined]
        assert resp.json()["error"]["code"] == "RESOURCE_NOT_FOUND"  # type: ignore[attr-defined]
        assert await _count(db_session) == 0

    async def test_a_made_up_concept_is_a_404(
        self, client: AsyncClient, db_session: AsyncSession, lab_on: None
    ) -> None:
        _, auth = await _learner(db_session, "concept@example.com")
        await _allow(client, auth)
        resp = await _send(client, auth, {**SESSION_MARK, "concept_id": str(uuid.uuid4())})
        assert resp.status_code == 404  # type: ignore[attr-defined]

    async def test_profile_and_delete_only_touch_the_callers_events(
        self, client: AsyncClient, db_session: AsyncSession, lab_on: None
    ) -> None:
        alice, alice_auth = await _learner(db_session, "alice-del@example.com")
        bob, bob_auth = await _learner(db_session, "bob-del@example.com")
        for auth in (alice_auth, bob_auth):
            await _allow(client, auth)
        await _send(client, alice_auth, SESSION_MARK, SESSION_MARK)
        await _send(client, bob_auth, SESSION_MARK)

        profile = (await client.get("/api/v1/intelligence/learner_lab/profile", **bob_auth)).json()[
            "data"
        ]
        assert profile["event_count"] == 1  # never Alice's two

        deleted = await client.delete("/api/v1/intelligence/learner_lab/events", **alice_auth)
        assert deleted.json()["data"]["deleted"] == 2
        assert await _count(db_session, alice.id) == 0
        assert await _count(db_session, bob.id) == 1  # Bob's history is untouched
        again = await client.delete("/api/v1/intelligence/learner_lab/events", **alice_auth)
        assert again.json()["data"]["deleted"] == 0


class TestRecorderNeverBreaksTheCaller:
    async def test_a_failing_insert_is_swallowed(
        self, client: AsyncClient, db_session: AsyncSession, lab_on: None
    ) -> None:
        user, auth = await _learner(db_session, "swallow@example.com")
        user_id = user.id  # a rollback expires the object
        await _allow(client, auth)
        # the database refuses an unknown kind; the hook must not raise
        await record_study_event(db_session, user_id, kind="bogus", source="quiz")
        assert await _count(db_session, user_id) == 0
        await record_study_event(
            db_session, user_id, kind="recall", source="flashcard", correct=True, latency_ms=10**9
        )
        stored = (await db_session.execute(select(LearnerEvent))).scalars().all()
        assert [e.latency_ms for e in stored] == [3_600_000]  # clamped, not dropped


class TestLabStaysIsolated:
    def test_the_lab_imports_nothing_from_the_rest_of_the_app(self) -> None:
        lab = Path(__file__).resolve().parents[1] / "app" / "intelligence" / "learner_lab" / "core"
        offenders: list[str] = []
        for path in lab.rglob("*.py"):
            for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
                names: list[str] = []
                if isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
                    names = [node.module]
                elif isinstance(node, ast.Import):
                    names = [a.name for a in node.names]
                offenders += [
                    f"{path.name}: {n}"
                    for n in names
                    if (n == "app" or n.startswith("app."))
                    and not n.startswith("app.intelligence.learner_lab.core")
                ]
        assert offenders == []
