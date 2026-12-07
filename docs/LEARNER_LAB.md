# Learner Lab in the app (Stage B)

The isolated lab (`backend/app/learner_lab/`, see its README) holds pure learner-intelligence ideas
tested on fake data. Stage B connects them to the real app one at a time, behind one switch. The lab
never imports the app; everything that touches the database or API lives in
`backend/app/learner_lab_adapters/`.

## Switch

`LEARNER_LAB_ENABLED` (default `false`). While off: nothing is recorded, and every `/api/v1/learner/*`
endpoint except `GET /learner/settings` answers 404. `GET /learner/settings` returns
`available: false`, so the UI hides the card. Add `LEARNER_LAB_ENABLED=false` to `.env.example`
(placeholder only). `LEARNER_EVENTS_BATCH_PER_MINUTE_PER_USER` (default 20) limits the batch endpoint.

## B1: event log

- Table `learner_events` (migration 0031): kind, source, correct, latency, difficulty, hints, optional
  subject and concept. **No free text**: no questions, answers or prompts are stored.
- Consent: `user_preferences.study_tracking_enabled` (default false) and `study_tracking_decided_at`.
  Nothing is recorded until the learner turns on **Settings > Learning > Learn from how I study**.
- Server hooks (`recorder.py`, never raise, run after the main commit): quiz submit (one `answer` per
  auto-graded question), flashcard review (`recall`), Revision Studio recall (`recall`), doubt popup
  (`doubt`).
- Browser marks: `POST /learner/events/batch` accepts only `session_start`, `session_end`,
  `revision_open`, `doubt`, `hint_request` (answers and recalls come from the server, so they cannot be
  invented). Up to 50 per call, unknown fields refused, rate limited, subject/concept must be the
  caller's (else 404).
- `GET /learner/profile`: plain-English summary built by the lab's `event_profile` from the caller's own
  events (last 90 days, newest 5000).
- `DELETE /learner/events`: hard-deletes all of the caller's events.

## B2: shadow mastery (rb-2)

`GET /learner/subjects/{subject_id}/mastery-shadow` runs the lab's prerequisite-aware mastery over a
subject's concepts, links and the app's own mastery estimates (`learner_concept_states`) and returns both
numbers side by side with the prerequisite lift and forgetting drop. **Shadow mode:** it only reads. No
learner-facing screen, schedule or recommendation uses it, and nothing is stored. Switching the app over
needs a comparison on real data first (the lab's own verdict is a small gain on fake data). Shared graph
loading is in `learner_lab_adapters/graph.py`; stability uses the lab default because the app does not
store a per-learner forgetting speed yet.

## B3: root-cause diagnosis

`GET /learner/subjects/{subject_id}/concepts/{concept_id}/diagnosis` ranks up to three earlier concepts
(by prerequisite links) most likely behind a struggle, with the path and a plain reason. A concept that
is not in the caller's subject is a 404. The UI is a "Why might I be stuck?" button in the knowledge
graph concept panel, hidden unless the lab is on, and the answer always carries a "possible starting
points, not a verdict" note. The lab's own verdict for this idea was a tie with its baseline on a weak
test (I-03), so treat the ranking as a suggestion.

## B4: revision budget

`GET /learner/subjects/{subject_id}/revision-plan?minutes=N` (5 to 240) picks the concepts worth
revising in N minutes, prerequisites first, using the lab's graph-aware selection. Inputs chosen in the
adapter: importance = how many concepts list it as a prerequisite (0.3 to 1), predicted recall = mastery
after forgetting, 6 minutes per concept (lab default; the app has no per-concept time yet), and only
practised concepts are offered. Read-only: it does not schedule anything or touch flashcard schedules.
UI: "Short on time?" card at the top of the Revision Studio, hidden unless the lab is on.

## B5: try first (hint policy)

`POST /learner/hint-policy` takes the situation (attempts, seconds, hints given, exam mode, whether the
learner demanded the answer, doubt popup, optional concept) and returns a level (ask to try, nudge,
hint, worked step, full answer), a reason and a one-line instruction. Mastery comes from the caller's own
concept state, habits from their own events; a concept that is not theirs is a 404. It is a pure
decision: nothing is stored, and it never grants or withholds access (permissions stay in code). It is
**not yet connected to the tutor prompt**: the tutor has no hint control and changing prompts is a
separate, reviewed step. The lab's verdict used invented learner assumptions (I-21), so this needs a
real pilot before it shapes what learners see.

## B6: topic ratings (Elo)

`GET /learner/ability` replays the caller's own graded quiz answers (questions that have a topic) in
time order and returns a rating per topic (around 1000), how many answers it rests on and the chance of
a medium question. Question difficulty starts from the generator's easy/medium/hard label and is
adjusted only by this learner's answers: **other learners' answers are never read**, so ratings are
personal and rough, not calibrated across people. Topics with fewer than 3 answers are not shown. No
UI yet: the numbers are relative and need a design that does not read as a grade. Quiz recording (B1)
is covered end to end in `tests/study/test_learner_lab_quiz.py`.

## B7: reminder preview

`GET /learner/nudge-preview` shows what the lab's reminder scheduler would decide right now: from the
caller's due flashcards and their own study habit (recorded events) it says whether a reminder would go
out, why or why not, when it would look again, and the plain message text. **Nothing is ever sent**
(`sends_anything` is always false): the app has no reminder delivery, no reminder opt-in and no record of
past reminders, and sending email or push to learners needs its own decision on consent, channel and
unsubscribe. With no history the back-off and daily/weekly caps cannot be exercised yet. The "about N
minutes" in the text assumes half a minute per card. The lab's own result (I-33) leaned on invented
annoyance assumptions, so this needs a real pilot before anything is sent.

## B8: edge confidence (not built, on purpose)

The lab's idea combines how confident the text is about a link with what *many learners'* behaviour says
about it (do learners who know A do better on B?). Two reasons it is not connected:

1. **Privacy and scoping.** It needs answers pooled across users. Every query in this app is scoped to
   its owner, and pooling one learner's results into another's graph is a product and consent decision,
   not an adapter detail. Inside one learner's own data the evidence is always "uninformative" (a single
   learner), so an endpoint would return the text confidence unchanged and do nothing.
2. **The lab says it is not ready.** Its simulation (I-40) was worse than the text-only baseline because
   learner evidence is confounded by overall ability: it caught 0 of 46 wrong links. It needs rework
   (control for ability) before it should touch real graphs.

To revisit: decide whether and how aggregate, anonymised link evidence may be used, fix the confound in the
lab, then build a review queue that only ever suggests (never deletes or hides) links.

## Not wired yet

- Tutor hint requests: the tutor has no hint control yet, so no `hint_request` is recorded by the server and the B5 policy is not used by the tutor.
- Browser sender for session start/end: the endpoint exists and is tested; no page calls it yet.

## Later steps

B2 mastery rb-2 in shadow mode, B3 root-cause diagnosis, B4 revision budget, B5 tutor try-first, B6 Elo,
B7 nudges, B8 edge confidence. Known weak lab modules (forgetting estimate, diagnosis test, edge
confidence confound) need rework before B2/B3/B8.
