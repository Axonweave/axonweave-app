"""Registers the usage signals and the event kinds that belong to them. Imported once by the
intelligence root router so the registry is filled before any request is served."""

from app.intelligence.shared.signals import Signal, register_kind, register_signal
from app.intelligence.usage_signals.core.events import SPECS

for _signal in (
    Signal(
        "learner_lab.results", "Whether your quiz and flashcard answers were right", "learner_lab"
    ),
    Signal("learner_lab.hints", "When you ask for a hint", "learner_lab"),
    Signal("usage.page_open", "Which screens and features you open", "usage_signals"),
    Signal("usage.session", "When a study session starts and ends", "usage_signals"),
    Signal("usage.abandoned", "Sessions you leave unfinished", "usage_signals"),
    Signal(
        "usage.tutor_activity",
        "How many tutor messages you send and how long they are (never the words)",
        "usage_signals",
    ),
    Signal(
        "usage.doubt_use", "That you used the doubt popup and which quick action", "usage_signals"
    ),
    Signal(
        "usage.enactment", "When the app offered you a short recall after reading", "usage_signals"
    ),
    Signal(
        "usage.repair",
        "That you asked again after an explanation, and which style it was",
        "usage_signals",
    ),
    Signal(
        "usage.doubted_passages",
        "Which part of an answer you doubted (positions only, never the words)",
        "usage_signals",
    ),
    Signal("usage.energy", "How you say you feel at the start of a session", "learner_model"),
    Signal("usage.study_mode", "Which study mode you pick", "usage_signals"),
):
    register_signal(_signal)
for _spec in SPECS:
    register_kind(_spec.kind, _spec.signal_key)
