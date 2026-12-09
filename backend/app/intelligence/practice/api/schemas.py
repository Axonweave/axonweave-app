"""Shapes of the practice endpoints (names prefixed `Practice`)."""

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict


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
