"""Personal experiments: a week without one feature, judged by the learner's own later recall.

Needs the learner's explicit consent and their study-tracking consent. The feature is switched off
through the learner's own setting and put back when the week ends or they stop."""

from __future__ import annotations

import uuid
from datetime import timedelta
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.intelligence.flags import is_enabled
from app.intelligence.shared.clock import now_utc
from app.intelligence.shared.consent import get_consent
from app.intelligence.trust.core.personal_experiments import FEATURES, Params, compare
from app.intelligence.trust.data.experiments import ExperimentRepository
from app.intelligence.trust.data.models import PersonalExperiment
from app.intelligence.trust.service.errors import ExperimentInvalidError, ExperimentUnavailableError
from app.intelligence.tutor_policy.data.repository import TutorPolicyRepository

P = Params()


async def _restore(db: AsyncSession, row: PersonalExperiment) -> None:
    if row.feature == "try_first":
        await TutorPolicyRepository(db).set_try_first(row.user_id, row.previous_value)


async def settle(db: AsyncSession, user_id: uuid.UUID) -> None:
    """Ends a running experiment whose week is over and puts the setting back. Cheap; call often."""
    repo = ExperimentRepository(db)
    row = await repo.running(user_id)
    if row is not None and now_utc() >= row.ends_at:
        await _restore(db, row)
        row.status, row.ended_at = "finished", row.ends_at
        await db.commit()


def _result(
    row: PersonalExperiment, counts: tuple[tuple[int, int], tuple[int, int]]
) -> dict[str, Any]:
    (bc, bn), (tc, tn) = counts
    r = compare(bc, bn, tc, tn, P)
    return {
        "verdict": r.verdict,
        "baseline_accuracy": r.baseline_accuracy,
        "trial_accuracy": r.trial_accuracy,
        "difference": r.difference,
        "low": r.low,
        "high": r.high,
        "baseline_answers": r.baseline_answers,
        "trial_answers": r.trial_answers,
        "note": r.note,
    }


async def _counts(
    db: AsyncSession, row: PersonalExperiment
) -> tuple[tuple[int, int], tuple[int, int]]:
    repo = ExperimentRepository(db)
    end = row.ended_at or now_utc()
    base = await repo.recall_counts(
        row.user_id, row.started_at - timedelta(days=P.baseline_days), row.started_at
    )
    trial = await repo.recall_counts(row.user_id, row.started_at, end)
    return base, trial


async def state(db: AsyncSession, user_id: uuid.UUID) -> dict[str, Any]:
    await settle(db, user_id)
    repo = ExperimentRepository(db)
    running = await repo.running(user_id)
    done = await repo.latest_done(user_id)
    features = [
        {"key": k, "label": label}
        for k, (label, flag) in FEATURES.items()
        if is_enabled(flag, str(user_id))
    ]
    out: dict[str, Any] = {"features": features, "running": None, "result": None}
    if running is not None:
        day = min(P.experiment_days, (now_utc() - running.started_at).days + 1)
        out["running"] = {
            "feature": running.feature,
            "label": FEATURES[running.feature][0],
            "day": day,
            "days": P.experiment_days,
        }
    if done is not None:
        out["result"] = {
            "feature": done.feature,
            "label": FEATURES[done.feature][0],
            "stopped_early": done.status == "stopped",
            **_result(done, await _counts(db, done)),
        }
    return out


async def start(
    db: AsyncSession, user_id: uuid.UUID, feature: str, consent: bool
) -> dict[str, Any]:
    if feature not in FEATURES or not consent:
        raise ExperimentInvalidError
    if not is_enabled(FEATURES[feature][1], str(user_id)):
        raise ExperimentUnavailableError
    if not (await get_consent(db, user_id)).tracking:
        raise ExperimentUnavailableError  # nothing to judge by without study tracking
    await settle(db, user_id)
    repo = ExperimentRepository(db)
    if await repo.running(user_id) is not None:
        raise ExperimentInvalidError
    now = now_utc()
    previous = await TutorPolicyRepository(db).try_first(user_id) or "light"
    await TutorPolicyRepository(db).set_try_first(user_id, "off")
    repo.add(
        PersonalExperiment(
            user_id=user_id,
            feature=feature,
            status="running",
            consented_at=now,
            started_at=now,
            ends_at=now + timedelta(days=P.experiment_days),
            previous_value=previous,
        )
    )
    await db.commit()
    return await state(db, user_id)


async def stop(db: AsyncSession, user_id: uuid.UUID) -> dict[str, Any]:
    row = await ExperimentRepository(db).running(user_id)
    if row is not None:
        await _restore(db, row)
        row.status, row.ended_at = "stopped", now_utc()
        await db.commit()
    return await state(db, user_id)
