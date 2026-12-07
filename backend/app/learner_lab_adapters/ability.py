"""B6: a rating of how strong the learner is on each quiz topic (Elo style).

Replays the learner's own graded quiz answers in time order. Question difficulty starts from the
generator's label (easy, medium, hard) and is adjusted by this learner's answers only: other
learners' answers are never read, so a question's rating here is personal and rough. Ratings are
relative numbers around 1000, shown with how many answers they rest on, never as a grade."""

from __future__ import annotations

import uuid
from collections import Counter
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.learner_lab.contracts import Params
from app.learner_lab.elo import Attempt, expected, run_events
from app.learner_lab_adapters.errors import LearnerLabDisabledError
from app.learner_lab_adapters.repository import LearnerEventRepository

MAX_ANSWERS = 5000
MAX_TOPICS = 100
MIN_ANSWERS_SHOWN = 3  # fewer answers than this is too thin to rate
LABEL_OFFSET = {"easy": -200.0, "medium": 0.0, "hard": 200.0}


async def topic_abilities(db: AsyncSession, user_id: uuid.UUID) -> dict[str, Any]:
    if not get_settings().learner_lab_enabled:
        raise LearnerLabDisabledError
    params = Params()
    rows = await LearnerEventRepository(db).graded_topic_answers(user_id, MAX_ANSWERS)
    attempts = [
        Attempt(str(user_id), topic, str(qid), correct, at) for qid, topic, _, correct, at in rows
    ]
    initial = {
        str(qid): params.initial_rating + LABEL_OFFSET.get(d, 0.0) for qid, _, d, _, _ in rows
    }
    ability, _ = run_events(attempts, initial, params)
    answers = Counter(a.topic for a in attempts)
    topics = [
        {
            "topic": topic,
            "rating": round(rating),
            "answers": answers[topic],
            "chance_on_a_medium_question": round(
                expected(rating, params.initial_rating, params), 2
            ),
        }
        for (_, topic), rating in ability.items()
        if answers[topic] >= MIN_ANSWERS_SHOWN
    ]
    topics.sort(key=lambda t: (-int(str(t["answers"])), str(t["topic"]).lower()))
    return {
        "baseline": round(params.initial_rating),
        "answers_used": len(attempts),
        "topics": topics[:MAX_TOPICS],
    }
