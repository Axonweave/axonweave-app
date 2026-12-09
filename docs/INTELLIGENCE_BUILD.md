# Intelligence build: instructions for Claude Code

Read this file and `docs/intelligence_plan.xlsx` completely, then build every row of the Plan tab whose Status is "Not started", in one continuous run. The sheet is the specification for each feature. This file is the rulebook for how to build them.

Goal: make Axonweave understand each learner (how they use the app, what they know, how they learn) and react to it, so the app feels dynamic and personal.

## 1. Scope

- Build the 68 rows marked "Not started", in Order. Rows marked Done are already built. Rows marked Later (notifications) or Parked are out of scope: skip them.
- Work in one run. Do not stop to ask questions. When something is ambiguous, pick the simplest reasonable approach, build it, and note the choice in the row's Notes.
- Before writing code, read `CLAUDE.md`, `docs/WORKFLOW.md`, `docs/DECISIONS.md`, and the existing code you will touch or reuse: `backend/app/learner_lab` and `backend/app/learner_lab_adapters` (the 8 built ideas), `backend/app/modules/ai`, `modules/study`, `modules/revision`, `revision_studio`, `backend/app/knowledge`, and `frontend/src/features`. Find real file names yourself; do not guess them.
- Read `.env` never. Never commit secrets or `testdata-private/`.

## 2. Git

- Create one branch `feat/intelligence-modules` from an up-to-date `main`. Stop and report if the working tree is dirty.
- One commit per row, Conventional Commits, for example `feat(usage-signals): enactment gap detector`.
- End every commit message with these two lines:
  `Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>`
  `Claude-Session: https://claude.ai/code/session_011QXJjhwdAYw66qzyat2CWr`
- Never push. Never merge. Never use `--no-verify`.

## 3. Folder structure

Everything lives under one parent. Nothing from this build goes anywhere else, except small hooks into existing files (see section 8).

```
backend/app/intelligence/
  flags.json                 every flag, all off by default
  flags.local.json           dev overrides, git-ignored
  flags.py                   is_enabled(key, user_id=None); require_flag(key)
  shared/                    consent, signal registry, privacy helpers, clock, common schemas, explain-why
  learner_lab/               the 8 built ideas
  usage_signals/             how the app is used
  learner_model/             what the learner knows and feels
  tutor_policy/              how the tutor behaves
  practice/                  how the learner practises and remembers
  planning/                  time and exams
  experience/                the feel of opening and leaving the app
  graph_learning/            Revision Studio and the knowledge graph
  inputs/                    new ways to bring material in
  trust/                     consent and honesty
  social/                    studying with others
  notifications/             placeholder, empty (manifest only), built later
  builder_tools/             placeholder, empty (manifest only), built later

Each module (except the two placeholders):
  manifest.py                name, version, the flags it declares
  core/                      pure algorithms, one file per idea (see the sheet's File column)
  api/                       routes and schemas
  data/                      models and repository
  service/                   joins core and data
  sim/                       only where an idea truly needs a simulation

frontend/src/features/intelligence/<module-name>/   screens and components, one folder per module
frontend/src/features/intelligence/shared/          event sender, consent hook, useFlags hook
frontend/src/lib/api/intelligence/                  one client file per module
```

Create a subfolder or file only when a row needs it. Module and file names come from the sheet's Module and File columns.

## 4. Flags (never in .env)

- All flags are declared in `backend/app/intelligence/flags.json`. Never add a flag, key or setting for these features to `.env`, `.env.example` or `core/config.py`. Remove `LEARNER_LAB_ENABLED` everywhere (row F2).
- Entry shape: `{"enabled": false, "description": "...", "risk": "...", "requires": [], "rollout_percent": 100, "allow_users": []}`. Key format `<module>.<feature>`, taken from the sheet's Flag key column. Add the key in the same commit as the feature, with `enabled` false.
- `flags.py`: `is_enabled(key, user_id=None)`. A flag is on only if it is enabled in the file (or overridden in `flags.local.json`), every flag in `requires` is on, and the user passes the rollout (stable hash of the user id against `rollout_percent`, or listed in `allow_users`). Unknown keys are off.
- `require_flag(key)` is a FastAPI dependency that answers 404 when the flag is off.
- `GET /api/v1/intelligence/flags` returns the keys that are on for the current learner. The frontend `useFlags` hook reads it, and every new screen renders nothing when its flag is off.
- Consent is separate from flags: a flag says the feature exists; consent says this learner is tracked. Recording behaviour needs both.

## 5. Privacy and data

- Never store free text from learners in event or signal tables (no questions, answers, messages, doubts). Store ids, counts, numbers and categories only.
- Every query is scoped to the owner. A resource the user does not own answers 404.
- Every recorded signal registers itself in the signal registry (`shared`, created in row F3) with a key, a description and a default. The privacy dashboard lists them and lets the learner switch each off. A switched-off signal records nothing.
- Anything shown to anyone but the learner (rooms, challenges, shared maps, mentor digest) needs the learner's explicit action each time, shows no private notes, and can be revoked.
- No pooling of data across learners. Shared aggregates, where a row needs them, require a minimum of 5 learners before anything is shown.

## 6. How to build the algorithms

- `core/` is pure Python: standard library only, no imports from the rest of the app, no database, no network, no LLM calls. Frozen dataclasses. Same input gives the same output. "Now" is passed in, never read inside.
- Every tunable number lives in one `Params` dataclass per module with a one-line comment each. No magic numbers.
- Learning methods (bandits, per-learner fits) must have a safe fallback: with too little data they use a documented default and say so in their output.
- LLM-written text (names, rewrites, questions, feedback) goes through the existing AI provider layer and prompt templates. Anything that quotes a source passage must be checked against the passage, as the existing extraction does. Code does the selecting and ranking; the LLM only writes language.
- Reuse what exists: pgvector embeddings for similarity, the existing review scheduler, the doubt popup endpoints, the Revision Studio data, the knowledge-graph links.
- Do not add paid services or new heavy dependencies. If a capability is not available (for example the AI provider cannot take images or audio), build the feature behind a small interface, return a clear "not available" state to the UI, mark the row Done and say so in Notes. Do not mark it Blocked for that.
  - Speech to text for the voice viva uses the browser's speech recognition when present, with typed answers as the fallback.
  - Calendar-aware scheduling reads an uploaded `.ics` file; no external calendar connector.
  - Social features are invite-link only: no public rooms, no chat, no strangers.

## 7. Database, API and frontend

- Models in `<module>/data`. Migrations go in the single Alembic folder, named `intelligence_<module>_<what>`. There must be exactly one head at the end. Keep existing table names (the built learner tables are not renamed).
- Routes under `/api/v1/intelligence/<module>/...`, registered with a single include line in the main router. Keep the API envelope and the route, service, repository, model layering. Regenerate the frontend API types when the API changes.
- Frontend: reuse the existing design system and components. New screens are small, accessible, and hidden when their flag is off. Never block the main flow on a feature that fails: recording and suggestions must fail silently and never break the main request.

## 8. Hooks into existing files

Allowed and expected, kept to a few lines each: the main router include, the models import, the existing quiz, flashcard, Revision Studio and doubt-popup code (to record signals or call a feature), the tutor prompt builder (for tutor policy rows), the settings page, and the knowledge-graph and revision screens. Do not restructure those files beyond what a row needs.

## 9. Checks (no tests)

- Do not write any new test files and do not create any markdown documents. Put explanations in module docstrings and `manifest.py`.
- When a move changes import paths, update the existing tests that import the moved modules, nothing more.
- Before each commit run: `ruff check`, `ruff format --check` and `mypy` on `backend/app/intelligence` (and any backend file you changed), and for frontend changes `npm run lint` and `npx tsc --noEmit`. Fix what they report. At the end run `alembic heads` and confirm exactly one head.
- Do not run the full backend or frontend test suites.

## 10. The sheet (`docs/intelligence_plan.xlsx`)

- After each row, update only these cells in that row: Status, Last updated (YYYY-MM-DD) and Notes (one or two lines: what was built, where, anything left, any assumption). Commit the sheet change together with the row's code.
- Status values: "In progress" while working, "Done" when the code is committed and the checks pass, "Blocked" only for a real obstacle (explain it in Notes), never for a missing optional capability.
- Edit the file with `openpyxl` in a throwaway virtual environment outside the repo. Do not add it as a project dependency. Keep the dropdowns, formulas, colours and column widths exactly as they are. Do not change any other cell.
- If the run stops or the context resets, the sheet shows where to resume: start at the first row that is not Done.
- Respect the Depends on column: do not build a row before the rows it depends on are Done.

## 11. When finished

Report: how many rows are Done, which are Blocked and why, which flags exist (all off by default), and the exact lines to put in `flags.local.json` to try the features locally.
