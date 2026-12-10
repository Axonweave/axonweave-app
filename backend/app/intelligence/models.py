"""Imports every intelligence module's tables so the metadata (tests, Alembic) sees them.
`app/models/__init__.py` imports this one file; each new module's models get one line here."""

from app.intelligence.experience.data.models import ConceptMilestone
from app.intelligence.graph_learning.data.models import LearnerLinkChoice
from app.intelligence.learner_lab.data.models import LearnerEvent
from app.intelligence.learner_model.data.models import (
    InsightDismissal,
    LearnerGoal,
    MisconceptionCluster,
    SubjectExam,
)
from app.intelligence.planning.data.models import CalendarBlock
from app.intelligence.practice.data.models import FlawExercise, NoteRewrite
from app.intelligence.social.data.models import (
    FriendChallenge,
    FriendChallengeResult,
    MentorDigest,
    SharedMap,
    StudyRoom,
    StudyRoomMember,
)
from app.intelligence.trust.data.models import LocalProfileDay, PersonalExperiment
from app.intelligence.tutor_policy.data.models import DoubtCheck, TutorSettings
from app.intelligence.usage_signals.data.models import DoubtedPassage

__all__ = [
    "CalendarBlock",
    "ConceptMilestone",
    "FriendChallenge",
    "FriendChallengeResult",
    "MentorDigest",
    "SharedMap",
    "StudyRoom",
    "StudyRoomMember",
    "LocalProfileDay",
    "PersonalExperiment",
    "LearnerLinkChoice",
    "FlawExercise",
    "NoteRewrite",
    "DoubtedPassage",
    "InsightDismissal",
    "LearnerEvent",
    "LearnerGoal",
    "MisconceptionCluster",
    "SubjectExam",
    "DoubtCheck",
    "TutorSettings",
]
