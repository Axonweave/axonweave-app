# Revision Studio

A dynamic knowledge-graph revision board inside each subject. Decisions: D-148 to D-153 in `docs/DECISIONS.md`.
Code: `backend/app/revision_studio/` (logic), `backend/app/modules/revision_studio/` (routes and schemas),
`backend/app/models/revision_studio.py`, migration `0029`.

## Concept

Four things are dynamic, and none of them is hand-drawn:

1. **Content** comes from the learner's own documents. Topics, notes and links are derived from the subject's
   knowledge graph (Phase 6) and update when documents are added or changed.
2. **Layout** is chosen per topic from the relationships inside it (rule table below).
3. **State** comes from mastery. Colours and "what to revise next" follow every quiz, flashcard or recall result.
4. **Scope** goes subject overview, then topic board, then a single note with its source quote.

A topic holds at most 8 notes. Each note has a title (at most 40 characters), a one-line body (at most 90) and one
source passage with a verbatim quote. In **Recall** the learner hides the one-liners, reveals one, and marks "Got it"
or "Forgot". That result is learner evidence and updates mastery.

## Layout rules

`choose_layout(concepts, links)` in `app/revision_studio/layout.py` is a pure function. The first match wins.

| Order | Layout | Condition |
|---|---|---|
| 1 | contrast | At least one CONTRASTS_WITH link joining two concepts that each have their own related concepts. Two sides, side by side |
| 2 | cycle | A directed cycle of at least 3 concepts over PREREQUISITE_OF, DEPENDS_ON or USES links |
| 3 | tree | At least 60% of links are IS_A, PART_OF or EXAMPLE_OF, and they form a tree with one root |
| 4 | flow | PREREQUISITE_OF or DEPENDS_ON forms a directed acyclic graph with a longest path of at least 3 |
| 5 | web | One concept has at least half of all the topic's links (a hub) |
| 6 | cluster | Anything else |

How the table's open points are applied (D-149): the longest path counts concepts; in a flow `A PREREQUISITE_OF B` puts
A first and `A DEPENDS_ON B` puts B first; a cycle follows stored link directions; a hub needs at least 3 links;
IS_A, PART_OF and EXAMPLE_OF all make the target the parent. The learner can override the layout
(`layout_override`) and the choice is remembered.

Relationship label text (no model): IS_A "kind of", PART_OF "part of", PREREQUISITE_OF "needed for", DEPENDS_ON
"depends on", RELATED_TO "related", CONTRASTS_WITH "opposite of", USES "uses", APPLIED_IN "applied in", EXAMPLE_OF
"example of".

## Colours

One mapping, `app/revision_studio/states.py` (D-152): STRONG and PROFICIENT are **remembered**, DEVELOPING is
**shaky**, LEARNING is **forgotten**, NOT_ASSESSED and INSUFFICIENT_EVIDENCE are **not_tested**. Read live from the
stored concept states on every request.

## Data model

| Table | Purpose |
|---|---|
| `revision_topics` | id, user_id, subject_id, `key` (stable), title, chapter_id, `layout_type`, `layout_reason`, `layout_override`, `parent_topic_id`, `graph_signature` (hash of member concepts and links), `status` (`fresh` or `stale`) |
| `revision_notes` | id, user_id, topic_id, concept_id, title, body, `body_source` (`generated` or `user_edited`), `generation_hash`, `source_chunk_id`, `source_quote`, `sort_order` |

Both are derived data, owner-scoped with composite foreign keys, and cascade from the subject and the concept. The
migration also adds the `recall_note` learner-evidence source and the `revision_notes` AI usage kind.

## Endpoints

All under `/api/v1/subjects/{subject_id}/revision-studio`. They need an active session; a subject, topic or note that
is not the caller's is a 404; writes need CSRF like every cookie-authenticated write.

| Method and path | What it does |
|---|---|
| `GET /` | Overview: topics (layout, note count, mastery summary with counts per state and average), aggregated links between topics, `needs_review` count, `built`, `updating` |
| `GET /topics/{topic_id}` | Notes with live state, edges (type, label text, confidence, source quote), layout, `layout_reason`, `layout_override`, sub-topics |
| `PATCH /topics/{topic_id}` | `layout_override`: one of the six types, or null to clear |
| `PATCH /notes/{note_id}` | Edit the one-liner; sets `body_source` to `user_edited` |
| `POST /notes/{note_id}/recall` | `{ "result": "got_it" or "forgot" }`; records learner evidence and returns the note's new colour and the topic summary |
| `POST /refresh` | Rebuild the structure now (no model) and queue note generation. Rate limited (6 per minute per user). Returns 202 |

## Recall evidence

`LearnerEvidenceService.record_recall` writes one `learner_evidence` row per press, source type `recall_note`, value 1.0
or 0.0, then recalculates the concept's mastery (D-151). Reliability weight 0.5, below flashcards (0.7). Quiz and
flashcard weights and results are unchanged; `CALCULATION_VERSION` stays `rb-1`.

## Refresh behaviour

- **First build:** the learner's own request (`POST /refresh`). The overview of a subject with a graph but no studio
  returns `built: false`.
- **Structure** (`StudioBuilder.rebuild_structure`): deterministic and cheap, no model. Existing topics keep their key,
  title and concepts; new concepts join the topic they are most connected to, or start a topic (a sub-topic when the
  neighbour is full). New notes get a grounded fallback line at once.
- **Notes** (`StudioBuilder.generate_notes`, Celery task `revision_studio.rebuild_subject`): one provider call per stale
  topic. A line is kept only if its quote is found in the passage it cites; otherwise the stored definition is used.
  Cache key: hash of concept id, source chunk ids and prompt version. User-edited notes are never overwritten.
- **Graph changes:** when a graph job completes for a subject that already has a studio, its topics are marked stale and
  a rebuild is queued. Best effort: a failure is logged by type and never fails or blocks the graph job.
- **Without a worker or provider:** the fallback lines stand and `updating` is false. After a provider failure the topic
  stays `stale` and the next refresh or graph change retries.

## Frontend

Code: `frontend/src/features/revision-studio/`, API client `frontend/src/lib/api/revision-studio.ts` (types come from the
generated OpenAPI file, never hand-copied). It lives in each subject's learning environment as the **Revision Studio**
tab (`.../subjects/{id}/studio`), linked from the Knowledge Graph tab. It needs a folder (subject), so at workspace
level the tab explains that.

- **Overview** (`overview-map.tsx`): topic boxes joined by arrows labelled with the link count, coloured by mastery.
  Small screens show the same topics as a list. Arrows are also written out as text for screen readers.
- **Recaps** (`recap.tsx`): 30 seconds (one paragraph and a line per topic), 5 minutes (the open topic's concepts and
  source pages), Full detail (every concept with a mastery bar, loaded when a topic is expanded). All text is built from
  API data; with no notes yet only titles and mastery show.
- **Revise weakest first**: orders topics by need (forgotten counts double, then shaky), opens each in Recall mode and
  ends with a finished message. A deeper guided session with a summary is Prompt 3.
- **Topic board** (`topic-board.tsx`, `board-layout.ts`): sticky notes joined by SVG lines with arrowheads and labels.
  Positions are computed from `layout_type` and note order, never stored: cycle on a loop, flow in learning order in
  rows of three, tree by depth, contrast in two facing columns with a dashed line and shared notes underneath, web with
  the hub in the middle, cluster as a grid. A Layout menu overrides the layout (PATCH) and the reason line says why the
  layout was chosen. Sub-topics appear as "See more" notes. Below the `md` breakpoint the board is a vertical list with
  the relationship written between notes.
- **Read and Recall**: Recall hides the one-liners ("Tap to recall"); revealing shows "Got it" and "Forgot", which call
  the recall endpoint, recolour the note from the response and show "Saved". Revealed state is component state only.
- **States**: loading, empty (build button plus a link to the knowledge graph), "Updating" tag while a rebuild is
  queued (the overview is re-checked every 6 seconds, up to 12 times), and an error with retry.
- **Colours**: green remembered, amber shaky, red forgotten, grey not tested, always with an icon and a word. Keyboard:
  every note and topic is a button reachable by Tab; Enter opens it.

## Making it feel alive (Prompt 3)

- **What changed** (D-154): notes changed after the learner first visited carry a "New" tag until opened. The overview
  returns `new_since_visit`, `first_new_topic_id` and `last_visit_at`; `POST /visit` records a visit and
  `POST /notes/{note_id}/seen` clears one tag. Tables: `revision_studio_visits`, and `content_updated_at` and `seen_at`
  on `revision_notes` (migration `0030`).
- **Guided session** (D-155): `GET /session` returns about ten minutes of notes, weakest topics first and a weak note's
  weak prerequisites before it. The UI walks them in Recall style and ends with a summary of remembered, shaky and
  forgotten notes and what to do next.
- **Live colours** (D-156): refetch on focus and after every result; nothing is cached.
- **Why this map?**: a panel on each topic with the layout reason, how many notes came from each document, the last
  updated time and a "Rebuild this topic" action (it calls the refresh endpoint; only changed topics are regenerated).
