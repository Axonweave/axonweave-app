"""Should the tutor stay brief, ask a question, give a hint, or explain? Ordered rules.

Inputs are small counts and flags from the learner's own profile and recent events. The first rule
that applies wins. An explicit demand for the answer always wins. Pure standard library."""

from __future__ import annotations

from dataclasses import dataclass

QUIET, ASK, HINT, EXPLAIN = "quiet", "ask", "hint", "explain"
ACKS = ("ok", "okay", "thanks", "thank you", "got it", "i see", "makes sense", "cool")


@dataclass(frozen=True)
class Params:
    hint_reliance: int = 3  # hint requests in the recent window that count as leaning on hints
    wrong_streak: int = 2  # wrong answers in a row that call for a hint
    ack_max_chars: int = 20  # a message this short and matching ACKS is just an acknowledgement


@dataclass(frozen=True)
class Inputs:
    asked_for_answer: bool
    message: str
    hint_requests: int  # recent
    wrong_streak: int  # wrong answers in a row, most recent
    overconfident: bool  # calibration: "sure" answers are often wrong
    enactment_gap: bool  # lots of explanations read, little recalled
    repair_prone: bool  # the learner often has to re-ask after explanations


@dataclass(frozen=True)
class Gate:
    decision: str  # "quiet", "ask", "hint" or "explain"
    reason: str


LINES = {
    QUIET: "The learner only acknowledged. Reply in one short line and wait for them.",
    ASK: "Before explaining, ask the learner one short question to check what they already think.",
    HINT: "Give a hint and one guiding question, not the full answer.",
}


def decide(i: Inputs, params: Params | None = None) -> Gate:
    p = params or Params()
    text = " ".join(i.message.lower().split()).strip(" .!")
    if i.asked_for_answer:
        return Gate(EXPLAIN, "asked_for_answer")
    if len(text) <= p.ack_max_chars and text in ACKS:
        return Gate(QUIET, "acknowledgement")
    if i.overconfident and i.wrong_streak >= 1:
        return Gate(ASK, "overconfident")
    if i.enactment_gap:
        return Gate(ASK, "enactment_gap")
    if i.hint_requests >= p.hint_reliance:
        return Gate(ASK, "hint_reliance")
    if i.wrong_streak >= p.wrong_streak:
        return Gate(HINT, "wrong_streak")
    if i.repair_prone:
        return Gate(EXPLAIN, "repair_prone")  # re-asks mean the first explanation must be full
    return Gate(EXPLAIN, "default")


def instruction(g: Gate) -> str | None:
    return LINES.get(g.decision)
