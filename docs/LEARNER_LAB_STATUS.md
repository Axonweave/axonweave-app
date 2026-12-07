# Learner Lab: status report (Stage A and Stage B)

Written 2026-12-07. This is the full record of what was built, what was tested, what is not done, and
what must be decided next. Companion documents: `docs/LEARNER_LAB.md` (how each integrated piece works),
`docs/LEARNER_LAB_PROMPTS.md` (the original build prompts), `backend/app/learner_lab/README.md` and
`backend/app/learner_lab/sim/report.md` (the lab and its simulation report).

## 1. The idea in one paragraph

The Learner Lab is a place to build and judge learner-intelligence ideas on fake, seeded data **before**
they touch the real app. Stage A built the lab (pure Python, no database, no network). Stage B connects the
ideas that earn it to the real app, one per branch, behind one feature flag that is off by default.
Simulations on fake data show code behaves as designed; they do **not** show learners learn more. That
needs a real pilot.

## 2. Stage A: the lab (done, merged earlier)

Location: `backend/app/learner_lab/`. Isolated: it imports nothing from the rest of the app (a test now
enforces this). Standard library only, pure functions, one `Params` dataclass for every tunable number.

| Idea | Module | What it does | Simulation verdict (seed 1) |
| --- | --- | --- | --- |
| I-01 | `event_profile.py` | Events to a learner profile (peak hour, latency, hint rate, forgetting speed, session length) | Mixed: peak hour right, forgetting-speed estimate worse than a constant |
| I-02 | `mastery_rb2.py` | Prerequisite-aware mastery with forgetting | Beats baseline (small, on log-loss) |
| I-03 | `diagnosis.py` | Root-cause suspects over prerequisite paths | Ties baseline (the test is weak) |
| I-15 | `elo.py` | Difficulty and ability ratings | Beats baseline |
| I-21 | `try_first.py` | Hint-level policy | Beats baseline, but on invented learner assumptions |
| I-31 | `revision_budget.py` | Time-budgeted revision selection | Beats baseline |
| I-33 | `nudges.py` | Habit-window reminder scheduler | Beats baseline, but churn depends on invented annoyance assumptions |
| I-40 | `edge_confidence.py` | Text plus learner-behaviour confidence for graph links | Worse than baseline (ability confound; caught 0 of 46 wrong links) |

Run: `docker compose exec backend python -m app.learner_lab.sim.run_all` (add `--fast` for a quick run;
`--fast` overwrites `sim/report.md`, so rerun without it to restore).

## 3. Stage B: integration into the app

Everything is behind `LEARNER_LAB_ENABLED` (default `false`). While off, nothing is recorded and every
`/api/v1/learner/*` endpoint answers 404 except `GET /learner/settings` (which reports `available: false`
so the UI hides the cards). Code lives in `backend/app/learner_lab_adapters/`; the lab never imports it.

| Step | Status | What exists |
| --- | --- | --- |
| B1 Event log | Done | Table `learner_events` (no free text), consent columns on `user_preferences`, migration 0031, endpoints `GET/PUT /learner/settings`, `POST /learner/events/batch`, `GET /learner/profile`, `DELETE /learner/events`, server recording hooks, Settings card "Learn from how I study" |
| B2 Shadow mastery | Done | `GET /learner/subjects/{id}/mastery-shadow`. Read-only comparison with the app's own mastery; nothing uses it |
| B3 Diagnosis | Done | `GET /learner/subjects/{id}/concepts/{cid}/diagnosis` and a "Why might I be stuck?" button in the knowledge-graph concept panel |
| B4 Revision budget | Done | `GET /learner/subjects/{id}/revision-plan?minutes=N` and a "Short on time?" card in the Revision Studio. Read-only |
| B5 Try first | Backend only | `POST /learner/hint-policy`. Pure decision. **Not connected to the tutor** |
| B6 Elo ratings | Backend only | `GET /learner/ability`. Own quiz answers only. No UI |
| B7 Nudges | Preview only | `GET /learner/nudge-preview`. **Never sends anything** |
| B8 Edge confidence | **Not built, on purpose** | See section 6 |

### Recording hooks (B1)
All hooks call `learner_lab_adapters/recorder.py`, run after the main work is committed, never raise, and
do nothing unless the flag is on **and** the learner has switched tracking on.

- Quiz submit: one `answer` event per auto-graded question (`modules/study/quiz_service.py`).
- Flashcard review: one `recall` event with the response time (`modules/revision/service.py`).
- Revision Studio recall: a `recall` event with subject and concept (`revision_studio/service.py`).
- Doubt popup: a `doubt` event (`modules/ai/routes.py`).
- Browser marks (`session_start`, `session_end`, `revision_open`, `doubt`, `hint_request`) go through the
  batch endpoint. The browser **cannot** report `answer` or `recall`; those come only from the server.

### Safety properties (all tested)
- Off by default; consent is separate and also off by default.
- Free text is never stored; unknown request fields are refused; batches are capped at 50 and rate limited.
- Every query is scoped to the owner; someone else's subject or concept is a 404 and leaks nothing.
- Learner can hard-delete all events at any time.
- Other learners' answers are never read (B6 uses the caller's own answers only).

## 4. Where everything is (all under `D:\axonweave-app`)

**Backend, new**
- `backend/app/learner_lab_adapters/`: `routes.py`, `schemas.py`, `service.py`, `repository.py`,
  `errors.py`, `recorder.py`, `graph.py`, `shadow_mastery.py`, `diagnosis.py`, `revision_plan.py`,
  `hint_policy.py`, `ability.py`, `nudge_preview.py`
- `backend/app/models/learner_event.py`
- `backend/alembic/versions/0031_learner_events.py`
- Tests: `backend/tests/test_learner_events.py`, `test_learner_shadow_mastery.py`,
  `test_learner_diagnosis.py`, `test_learner_revision_plan.py`, `test_learner_hint_policy.py`,
  `learner_lab_helpers.py`, `backend/tests/study/test_learner_lab_quiz.py`,
  `backend/tests/study/test_learner_lab_nudges.py`

**Frontend, new**
- `frontend/src/features/learner-lab/`: `study-tracking-card.tsx`, `why-stuck.tsx`,
  `revision-plan-card.tsx`, `learner-lab.test.tsx`
- `frontend/src/lib/api/learner-lab.ts`

**Existing files edited**
`backend/app/api/v1/router.py`, `core/config.py`, `models/__init__.py`, `models/user_preferences.py`,
`modules/ai/routes.py`, `modules/revision/service.py`, `modules/study/quiz_service.py`,
`revision_studio/service.py`, `backend/tests/conftest.py` (the `lab_on` fixture),
`frontend/src/app/(app)/settings/page.tsx`, `features/knowledge/node-detail-panel.tsx`,
`features/revision-studio/revision-studio.tsx`, `types/api.generated.ts` (regenerated).

**Docs**
`docs/LEARNER_LAB.md`, `docs/LEARNER_LAB_STATUS.md` (this file), `docs/LEARNER_LAB_PROMPTS.md`.

## 5. How it was verified

- Backend: ruff, ruff format, mypy clean; one Alembic head (0031), upgrade and downgrade both run.
- 158 backend tests passed across the learner tests and the suites for the code that was hooked
  (quiz, flashcard review, learner API, users). **The whole backend suite was not run to completion**: it
  takes too long here, and an earlier attempt was stopped. Run it in CI before release.
- Frontend: lint, `tsc --noEmit`, prettier clean; 400 unit tests pass. The new UI has component tests.
  There are **no Playwright end-to-end tests** for the new cards.
- Lab simulations still run unchanged.
- Test environment note: the live Celery worker and beat containers make the study tests flaky. Stop them
  (`docker compose stop worker beat`) before running `tests/study`, then start them again.

## 6. What is left, and what needs a decision

### Not built or not connected
1. **B8 edge confidence.** Needs learner results pooled across users. The app scopes every query to its
   owner, so pooling is a privacy and consent decision, not an adapter detail. Inside one learner's data
   the evidence is always "uninformative". The lab version is also worse than its baseline because learner
   evidence is confounded by overall ability. To revisit: decide whether aggregate, anonymised link
   evidence is allowed, fix the confound in the lab, then build a review queue that only suggests.
2. **Tutor integration of B5.** The tutor has no hint control; changing prompts is a separate reviewed step.
   No `hint_request` event is recorded by the server for the same reason.
3. **Sending reminders (B7).** No delivery channel, reminder opt-in, unsubscribe or send history exists.
   Needs product decisions on consent and channel before anything is sent.
4. **Browser sender for session marks.** The endpoint is tested but no page calls it yet.
5. **B6 UI.** Ratings are relative numbers; a design that does not read as a grade is needed first.
6. **Doubt-popup hook** has no test through its route (the recorder itself is tested).
7. **B2 switch-over.** Shadow mode only. Replacing the app's mastery with rb-2 needs a comparison on real
   data first.
8. **`.env.example`**: add `LEARNER_LAB_ENABLED=false` (and optionally
   `LEARNER_EVENTS_BATCH_PER_MINUTE_PER_USER=20`). A deny rule stopped me from editing that file.
9. **Playwright tests** for the Settings card, the concept-panel button and the revision-plan card.
10. **Docs/DECISIONS.md**: no decision records were added for Stage B choices (consent default off, no
    cross-user pooling, preview-only reminders). Add them if you want them on the record.

### Known weak lab modules (rework before leaning on them)
- I-01 forgetting-speed estimate is worse than a constant.
- I-03 diagnosis test is too weak to separate it from the baseline.
- I-40 edge confidence is confounded by ability.
- I-21 and I-33 passed only on invented assumptions about learner behaviour; I-21 needs a real pilot.

### Housekeeping
- Stale remote branches possibly worth deleting (not touched): `autopilot/p3-2`, `autopilot/p4-5`,
  `autopilot/p5-0`, `phase5/complete`.
- The repo's rule "never push to main" was waived by you for these merges; `gh` is not installed, so
  merging is done locally.

## 7. Suggested next steps, in order
1. Add the `.env.example` line and run the full backend suite in CI.
2. Turn the flag on in a dev or staging stack, switch tracking on for a test user, and use the app for a
   week to see real events and the real B2 shadow numbers.
3. Decide on B8 pooling policy and B7 reminder delivery.
4. Rework the weak lab modules, then re-run the simulations.
5. Only then consider moving any learner-facing behaviour (mastery, hints, reminders) off shadow/preview.
