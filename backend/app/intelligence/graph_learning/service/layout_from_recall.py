"""Learns the learner's best board shape from their own recall results."""

from __future__ import annotations

import uuid
from collections import defaultdict
from datetime import timedelta

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.intelligence.flags import is_enabled
from app.intelligence.graph_learning.core.layout_from_recall import Choice, Trial, choose
from app.intelligence.learner_lab.data.models import LearnerEvent
from app.intelligence.shared.clock import now_utc
from app.models.revision_studio import RevisionNote, RevisionTopic

LOOKBACK_DAYS = 120
MIN_ANSWERS = 3  # answers on a topic's concepts before it counts as one trial


async def _trials(db: AsyncSession, user_id: uuid.UUID) -> list[Trial]:
    topics = (
        await db.execute(
            select(
                RevisionTopic.id, RevisionTopic.layout_type, RevisionTopic.layout_override
            ).where(RevisionTopic.user_id == user_id)
        )
    ).all()
    shape = {t: (c, o or c) for t, c, o in topics}
    notes = (
        await db.execute(
            select(RevisionNote.concept_id, RevisionNote.topic_id).where(
                RevisionNote.user_id == user_id
            )
        )
    ).all()
    topic_of: dict[uuid.UUID, list[uuid.UUID]] = defaultdict(list)
    for concept, topic in notes:
        topic_of[concept].append(topic)
    since = now_utc() - timedelta(days=LOOKBACK_DAYS)
    events = (
        await db.execute(
            select(LearnerEvent.concept_id, LearnerEvent.correct).where(
                LearnerEvent.user_id == user_id,
                LearnerEvent.created_at >= since,
                LearnerEvent.kind.in_(("answer", "recall")),
                LearnerEvent.correct.is_not(None),
                LearnerEvent.concept_id.is_not(None),
            )
        )
    ).all()
    right: dict[uuid.UUID, int] = defaultdict(int)
    seen: dict[uuid.UUID, int] = defaultdict(int)
    for concept, ok in events:
        for topic in topic_of.get(concept, []):
            seen[topic] += 1
            right[topic] += 1 if ok else 0
    return [
        Trial(shape[t][0], shape[t][1], right[t] / seen[t])
        for t in seen
        if t in shape and seen[t] >= MIN_ANSWERS
    ]


async def learned_layout(
    db: AsyncSession, user_id: uuid.UUID, topic_id: uuid.UUID, computed: str
) -> Choice:
    """The layout to open a topic in. The rule-based one until the learner's own history says
    another shape helped them recall more."""
    day = now_utc().date().isoformat()
    return choose(computed, await _trials(db, user_id), f"{user_id}:{computed}:{day}")


def enabled(user_id: uuid.UUID) -> bool:
    return is_enabled("graph_learning.layout_from_recall", str(user_id))
