"""Suggests the ten most informative questions of one of the learner's own quizzes."""

from __future__ import annotations

import uuid
from collections import Counter
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.intelligence.learner_lab.core.contracts import Params as EloParams
from app.intelligence.learner_lab.core.elo import Attempt, run_events
from app.intelligence.learner_lab.data.repository import LearnerEventRepository
from app.intelligence.learner_lab.service.ability import LABEL_OFFSET, MAX_ANSWERS
from app.intelligence.practice.core.adaptive_quiz import Item, Params, pick
from app.intelligence.practice.service.errors import PracticeNotFoundError
from app.models.quiz import QuizQuestion


async def suggest(db: AsyncSession, user_id: uuid.UUID, quiz_id: uuid.UUID) -> dict[str, Any]:
    questions = (
        (
            await db.execute(
                select(QuizQuestion)
                .where(QuizQuestion.quiz_id == quiz_id, QuizQuestion.user_id == user_id)
                .order_by(QuizQuestion.display_order)
            )
        )
        .scalars()
        .all()
    )
    if not questions:
        raise PracticeNotFoundError  # no such quiz for this learner (or an empty one)
    elo = EloParams()
    rows = await LearnerEventRepository(db).graded_topic_answers(user_id, MAX_ANSWERS)
    attempts = [Attempt(str(user_id), t, str(q), ok, at) for q, t, _, ok, at in rows]
    initial = {str(q): elo.initial_rating + LABEL_OFFSET.get(d, 0.0) for q, _, d, _, _ in rows}
    ability_by_key, difficulty = run_events(attempts, initial, elo)
    ability = {topic: r for (_, topic), r in ability_by_key.items()}
    counts = Counter(a.topic for a in attempts)
    items = [
        Item(
            str(q.id),
            q.topic,
            difficulty.get(str(q.id), elo.initial_rating + LABEL_OFFSET.get(q.difficulty, 0.0)),
        )
        for q in questions
    ]
    picks = pick(items, ability, counts, elo, Params())
    order = {str(q.id): q.display_order for q in questions}
    return {
        "total": len(questions),
        "picks": [
            {
                "question_id": uuid.UUID(x.question_id),
                "number": order[x.question_id] + 1,
                "topic": x.topic,
                "chance": x.chance,
                "reason": x.reason,
            }
            for x in picks
        ],
    }
