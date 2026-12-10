"""Shapes of the practice endpoints (names prefixed `Practice`)."""

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class PracticeTimingOut(BaseModel):
    default_retention: float
    retention: float  # the target the scheduler uses for this learner
    basis: str  # "history" or "default"
    reviews: int  # on-time reviews behind the fit
    observed: float | None  # share of those recalled


class PracticeTimingResponse(BaseModel):
    success: bool = True
    data: PracticeTimingOut


class PracticeFadeIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    subject_id: uuid.UUID
    note_id: uuid.UUID


class PracticeSegmentOut(BaseModel):
    text: str
    hidden: bool


class PracticeFadeOut(BaseModel):
    mastery: float | None
    hidden_words: int
    segments: list[PracticeSegmentOut]


class PracticeFadeResponse(BaseModel):
    success: bool = True
    data: PracticeFadeOut


class PracticeConceptMixOut(BaseModel):
    concept_id: str
    name: str
    prerequisites: int  # transitive prerequisite count
    depth: int  # longest prerequisite chain
    mode: str  # "interleave" or "block"


class PracticeMixResponse(BaseModel):
    success: bool = True
    data: list[PracticeConceptMixOut]


class PracticeRatioOut(BaseModel):
    learner_chars: int
    ai_chars: int
    ratio: float | None  # learner share 0 to 1; null while there is too little to show
    band: str  # "too_little", "mostly_ai", "mixed" or "mostly_you"


class PracticeRatioResponse(BaseModel):
    success: bool = True
    data: PracticeRatioOut


class PracticeStreakOut(BaseModel):
    goal: int  # today's goal, in reviews
    state: str  # "new", "on_track", "short_break" or "long_break"
    message: str
    days_since_active: int | None
    rhythm_days: int


class PracticeStreakResponse(BaseModel):
    success: bool = True
    data: PracticeStreakOut


class PracticeEffortOut(BaseModel):
    today: float
    cap: float
    capped: bool
    week: float
    spaced_today: int


class PracticeEffortResponse(BaseModel):
    success: bool = True
    data: PracticeEffortOut


class PracticePickOut(BaseModel):
    question_id: uuid.UUID
    number: int  # the question's position in the quiz, from 1
    topic: str
    chance: float  # predicted chance of answering it correctly
    reason: str  # "uncertain_topic" or "right_level"


class PracticeAdaptiveOut(BaseModel):
    total: int
    picks: list[PracticePickOut]


class PracticeAdaptiveResponse(BaseModel):
    success: bool = True
    data: PracticeAdaptiveOut


class PracticeRewriteOut(BaseModel):
    style: str  # "analogy", "example", "simpler" or "steps"
    body: str
    created_at: datetime


class PracticeRewriteStateOut(BaseModel):
    eligible: bool  # forgotten twice since the last rewrite
    latest: PracticeRewriteOut | None


class PracticeRewriteResponse(BaseModel):
    success: bool = True
    data: PracticeRewriteStateOut


class PracticeFlawIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    concept_id: uuid.UUID


class PracticeFlawOut(BaseModel):
    id: uuid.UUID
    concept: str
    sentences: list[str]  # which one is wrong is not included


class PracticeFlawResponse(BaseModel):
    success: bool = True
    data: PracticeFlawOut


class PracticeFlawAnswerIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    choice: int = Field(ge=0, le=9)


class PracticeFlawAnswerOut(BaseModel):
    correct: bool
    flaw_index: int
    correction: str


class PracticeFlawAnswerResponse(BaseModel):
    success: bool = True
    data: PracticeFlawAnswerOut


class PracticeFeedCardOut(BaseModel):
    id: uuid.UUID
    front: str
    back: str
    topic: str | None
    material_title: str
    subject_id: uuid.UUID | None


class PracticeFeedOut(BaseModel):
    cards: list[PracticeFeedCardOut]
    total_due: int  # all due cards; the feed shows only the first few
    size: int


class PracticeFeedResponse(BaseModel):
    success: bool = True
    data: PracticeFeedOut


class PracticePressureCardOut(BaseModel):
    id: uuid.UUID
    front: str
    back: str


class PracticePressureOut(BaseModel):
    minutes: int
    seconds_per_card: int
    cards: list[PracticePressureCardOut]


class PracticePressureResponse(BaseModel):
    success: bool = True
    data: PracticePressureOut


class PracticeDebriefOut(BaseModel):
    message: str


class PracticeDebriefResponse(BaseModel):
    success: bool = True
    data: PracticeDebriefOut


class PracticeFormatOut(BaseModel):
    format: str  # "quiz", "flashcards" or "reread"
    basis: str  # "default" (not enough history) or "history"
    trials: dict[str, int]  # rewarded sessions per format
    mean_reward: dict[str, float]  # average share of later answers right, per format


class PracticeFormatResponse(BaseModel):
    success: bool = True
    data: PracticeFormatOut


class PracticeVivaQuestionOut(BaseModel):
    concept: str
    question: str


class PracticeVivaResponse(BaseModel):
    success: bool = True
    data: PracticeVivaQuestionOut
