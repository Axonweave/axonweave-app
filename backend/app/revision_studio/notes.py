"""Pure note logic: what the model sees, how its answer is checked, and the fallback text.

The model is untrusted. It sees opaque tags (N1.., N1.P1..), never database ids. A generated line
is kept only when its quote is found, word for word (whitespace, case and quote-style insensitive),
in the passage it cites and the passage belongs to that concept. Anything else is discarded and the
note falls back to the concept's stored definition or to a trimmed excerpt. Nothing is logged here.
"""

from __future__ import annotations

import hashlib
import uuid
from collections.abc import Sequence
from dataclasses import dataclass

from pydantic import BaseModel, ConfigDict, Field

from app.ai.rag import escape_markup
from app.knowledge.normalise import normalise_passage
from app.models.revision_studio import NOTE_BODY_MAX, NOTE_QUOTE_MAX, NOTE_TITLE_MAX

PASSAGE_CHARS = 1500
MAX_PASSAGES_PER_CONCEPT = 3
MODE_LLM = "llm"
MODE_FALLBACK = "fallback"


@dataclass(frozen=True)
class Passage:
    chunk_id: uuid.UUID | None  # None for web evidence or a chunk that was reprocessed away
    text: str  # what the model is shown and what the quote is checked against
    quote: str  # the stored, already verified quotation from extraction (fallback source)
    quote_hash: str


@dataclass(frozen=True)
class ConceptInput:
    concept_id: uuid.UUID
    name: str
    definition: str | None
    description: str | None
    passages: tuple[Passage, ...]


@dataclass(frozen=True)
class NoteDraft:
    title: str
    body: str
    chunk_id: uuid.UUID | None
    quote: str


class _Item(BaseModel):
    model_config = ConfigDict(extra="ignore")

    concept: str = Field(min_length=1, max_length=20)
    title: str = Field(min_length=1, max_length=200)
    body: str = Field(min_length=1, max_length=400)
    source: str = Field(min_length=1, max_length=20)
    quote: str = Field(min_length=1, max_length=600)


class NotesOutput(BaseModel):
    model_config = ConfigDict(extra="ignore")

    notes: list[_Item] = Field(default_factory=list, max_length=20)


def clean_line(text: str, limit: int) -> str:
    """One plain line: no markup characters, no line breaks, capped."""
    return " ".join(text.replace("<", " ").replace(">", " ").split())[:limit].strip()


def trim_words(text: str, limit: int) -> str:
    """Cut at a word boundary, with an ellipsis, so a long definition still reads cleanly."""
    text = " ".join(text.split())
    if len(text) <= limit:
        return text
    cut = text[: limit - 1].rsplit(" ", 1)[0].rstrip(" ,;:.-") or text[: limit - 1]
    return cut + "…"


def note_hash(concept_id: uuid.UUID, passages: Sequence[Passage], prompt_version: str) -> str:
    """Cache key: the concept, the passages it rests on and the prompt version. A web passage has
    no chunk, so its quote hash stands in for it."""
    parts = sorted(str(p.chunk_id) if p.chunk_id else f"q:{p.quote_hash}" for p in passages)
    body = f"{concept_id}|{','.join(parts)}|{prompt_version}"
    return hashlib.sha256(body.encode("utf-8")).hexdigest()


def excerpt(text: str, quote: str, limit: int = PASSAGE_CHARS) -> str:
    """At most `limit` characters of the passage, moved so the stored quote stays inside."""
    if len(text) <= limit:
        return text
    at = text.casefold().find(quote.casefold()) if quote else -1
    if at < 0 or at + len(quote) <= limit:
        return text[:limit]
    start = max(0, at - 200)
    return text[start : start + limit]


def fallback_note(concept: ConceptInput) -> NoteDraft:
    """Grounded without a model: the stored definition (or description), else the first stored
    quotation. The quote is always one that extraction already verified against the document."""
    first = concept.passages[0] if concept.passages else None
    source = concept.definition or concept.description
    body = trim_words(source or (first.quote if first else concept.name), NOTE_BODY_MAX)
    return NoteDraft(
        title=clean_line(concept.name, NOTE_TITLE_MAX) or "Concept",
        body=body[:NOTE_BODY_MAX],
        chunk_id=first.chunk_id if first else None,
        quote=(first.quote if first else "")[:NOTE_QUOTE_MAX],
    )


def build_turn(concepts: Sequence[ConceptInput]) -> tuple[str, dict[str, ConceptInput]]:
    """The user turn and the tag -> concept map used to check the answer."""
    blocks: list[str] = []
    tags: dict[str, ConceptInput] = {}
    for n, concept in enumerate(concepts, start=1):
        tag = f"N{n}"
        tags[tag] = concept
        lines = [f"CONCEPT {tag}: {clean_line(concept.name, 120)}"]
        for k, passage in enumerate(concept.passages, start=1):
            lines.append(
                f"<<<PASSAGE {tag}.P{k}>>>\n{escape_markup(passage.text)}\n<<<END PASSAGE>>>"
            )
        blocks.append("\n".join(lines))
    schema = (
        '{"notes": [{"concept": "N1", "title": str, "body": str, "source": "N1.P1", "quote": str}]}'
    )
    task = (
        f"TASK: Write one note per concept as JSON: {schema}. Title at most {NOTE_TITLE_MAX} "
        f"characters, body at most {NOTE_BODY_MAX} characters, quote copied exactly from the "
        'source passage. Leave a concept out if its passages do not support a line: {"notes": []}.'
    )
    return "CONCEPTS AND PASSAGES\n\n" + "\n\n".join(blocks) + "\n\n" + task, tags


def verify_notes(output: NotesOutput, tags: dict[str, ConceptInput]) -> dict[uuid.UUID, NoteDraft]:
    """Keep only the lines the passages support. Pure: no I/O."""
    kept: dict[uuid.UUID, NoteDraft] = {}
    for item in output.notes:
        concept = tags.get(item.concept.strip().upper())
        if concept is None or concept.concept_id in kept:
            continue
        source_tag = item.source.strip().upper()
        prefix, _, rest = source_tag.partition(".P")
        passage = None
        if prefix == item.concept.strip().upper() and rest.isdigit():
            index = int(rest) - 1
            if 0 <= index < len(concept.passages):
                passage = concept.passages[index]
        if passage is None:
            continue  # cites a passage that is not this concept's
        quote = normalise_passage(item.quote)
        if len(quote) < 3:
            continue
        if quote not in normalise_passage(passage.text) and quote not in normalise_passage(
            escape_markup(passage.text)
        ):
            continue  # not in the passage it cites: never shown as sourced
        body = clean_line(item.body, NOTE_BODY_MAX * 3)
        title = clean_line(item.title, NOTE_TITLE_MAX)
        if not body or len(body) > NOTE_BODY_MAX or not title:
            continue
        kept[concept.concept_id] = NoteDraft(
            title=title,
            body=body,
            chunk_id=passage.chunk_id,
            quote=" ".join(item.quote.split())[:NOTE_QUOTE_MAX],
        )
    return kept
