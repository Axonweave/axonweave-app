"""Pick the questions of a quiz that tell the most about what the learner knows. Pure.

For each question the chance the learner answers it correctly comes from their Elo ability on its
topic and the question's difficulty rating. A question near 50% is the most informative. Topics the
learner has answered little on count more (their ability is uncertain), and each extra pick from
the same topic counts less, so the ten questions map the whole chapter."""

from __future__ import annotations

from collections import Counter
from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from app.intelligence.learner_lab.core.contracts import Params as EloParams
from app.intelligence.learner_lab.core.elo import expected


@dataclass(frozen=True)
class Params:
    size: int = 10
    topic_repeat_decay: float = 0.7  # weight of each further pick from the same topic
    default_topic: str = "general"


@dataclass(frozen=True)
class Item:
    question_id: str
    topic: str | None
    difficulty: float  # rating; the learner's own adjusted rating when it exists


@dataclass(frozen=True)
class Pick:
    question_id: str
    topic: str
    chance: float  # predicted chance of a correct answer
    reason: str  # fixed token: "uncertain_topic" or "right_level"


def pick(
    items: Sequence[Item],
    ability: Mapping[str, float],
    answers: Mapping[str, int],
    elo: EloParams,
    params: Params | None = None,
) -> list[Pick]:
    p = params or Params()
    taken: Counter[str] = Counter()
    left = list(items)
    out: list[Pick] = []
    while left and len(out) < p.size:
        best: tuple[float, Item, float, str] | None = None
        for it in left:
            topic = it.topic or p.default_topic
            a = ability.get(topic, elo.initial_rating)
            chance = expected(a, it.difficulty, elo)
            n = answers.get(topic, 0)
            uncertainty = 1.0 / (1.0 + n) ** 0.5
            score = chance * (1 - chance) * uncertainty * (p.topic_repeat_decay ** taken[topic])
            if best is None or (score, it.question_id) > (best[0], best[1].question_id):
                best = (score, it, chance, topic)
        assert best is not None
        _, it, chance, topic = best
        out.append(
            Pick(
                it.question_id,
                topic,
                round(chance, 2),
                "uncertain_topic" if answers.get(topic, 0) < 3 else "right_level",
            )
        )
        taken[topic] += 1
        left.remove(it)
    return out
