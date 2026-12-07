# Axonweave Learner Lab: build in a separate folder, integrate later

This file holds Claude Code prompts for the 8 shortlisted ideas from the ideas catalogue spreadsheet (I-01, I-02, I-03, I-15, I-21, I-31, I-33, I-40).

## The plan in one picture

1. **Stage A: build in a separate folder.** Everything lives in one self-contained package, `backend/app/learner_lab/`. It uses only the Python standard library. It does not import anything from the rest of the app (no database, no FastAPI, no Celery, no LLM). Each idea is a pure function plus a simulation script that proves it works on fake data.
2. **Stage B: integrate later.** Only after Stage A is merged and the simulations look good, a thin adapter layer connects the lab to the real database and endpoints, behind a feature flag.

Why this way: you can experiment and change the algorithms without touching the working app, the second developer is never blocked, and every idea can be judged on simulated data before real users exist.

## Folder layout (created in Stage A)

```
backend/app/learner_lab/
  README.md                 what this is, how to run simulations, rules
  contracts.py              plain dataclasses: Event, ConceptState, Edge, LearnerProfile, Params
  event_profile.py          I-01  events -> learner profile (pure)
  mastery_rb2.py            I-02  prerequisite-aware mastery with forgetting
  diagnosis.py              I-03  root-cause diagnosis
  elo.py                    I-15  difficulty and ability ratings
  try_first.py              I-21  hint-gating policy
  revision_budget.py        I-31  time-budgeted revision selection
  nudges.py                 I-33  habit-window nudge scheduler
  edge_confidence.py        I-40  dual-evidence edge confidence
  sim/
    __init__.py
    generate.py             fake learners, fake graph, fake events (seeded, deterministic)
    run_all.py              runs every simulation and prints a short report
    report.md               written by run_all.py (git-ignored if large)
```

## Rules for every prompt below (paste once at the top of each Claude Code session)

```
Read CLAUDE.md and docs/WORKFLOW.md first and follow them.

Rules for this task:
- Work only inside backend/app/learner_lab/ (create it if missing). Do not edit any other file, except where a prompt says so.
- The package must not import from anything else in backend/app (no db, models, services, settings, celery, llm). Standard library only, plus numpy ONLY if it is already a dependency; otherwise do not use it.
- No database, no migration, no new endpoint, no network calls, no LLM calls.
- Pure functions and frozen dataclasses. Same input must always give the same output. Pass "now" in as an argument; never call datetime.now() inside algorithms.
- All tunable numbers live in one Params dataclass in contracts.py with a short comment each. No magic numbers in the algorithms.
- Never read .env or print secrets. Never commit secrets or testdata-private/.
- Create a new branch from an up-to-date main (stop and tell me if the working tree is dirty). Never push to main. Never use --no-verify.
- Checks to run before the commit: ruff check, ruff format --check, mypy on backend/app/learner_lab. Fix what they report.
- Do not add unit-test files in this stage. The simulation script is the proof. (Tests come in Stage B.)
- Conventional Commits. End the commit message with:
  Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>
  Claude-Session: https://claude.ai/code/session_011QXJjhwdAYw66qzyat2CWr
- Do not push or merge. Stop after the commit and tell me what you built, the exact command to run the simulation, and what the simulation printed.
```

---

# STAGE A: build in the separate folder

## A0. Scaffold and contracts

Branch: `feat/learner-lab-scaffold`

```
[paste the rules block above]

Create the learner_lab package scaffold.

1. backend/app/learner_lab/__init__.py (empty docstring only).
2. backend/app/learner_lab/README.md: one page. What the lab is, the isolation rule (no imports from the rest of the app), how to run simulations (python -m app.learner_lab.sim.run_all from backend/), and a table listing the 8 modules with their idea ID (I-01, I-02, I-03, I-15, I-21, I-31, I-33, I-40) and status "not built".
3. backend/app/learner_lab/contracts.py with frozen dataclasses:
   - Event: learner_id (str), concept_id (str | None), kind (str: "answer", "recall", "doubt", "hint_request", "session_start", "session_end", "revision_open"), at (datetime, timezone aware), correct (bool | None), latency_ms (int | None), difficulty (float | None, 0 to 1), hints_used (int), source (str: "quiz", "flashcard", "tutor", "revision_studio", "doubt_popup").
   - Edge: from_id, to_id, relation (str, one of the nine existing relation types), text_confidence (float 0 to 1).
   - ConceptState: concept_id, mastery (float 0 to 1), confidence (float 0 to 1), last_seen (datetime | None), stability_days (float).
   - LearnerProfile: learner_id, active_hour_histogram (tuple of 24 floats), median_latency_ms, hint_rate, forgetting_speed (float), preferred_session_minutes (int).
   - Params: one frozen dataclass holding every tunable number used by the later modules. Start with sensible defaults and a one-line comment each; later prompts will add fields.
4. backend/app/learner_lab/sim/__init__.py and sim/generate.py: seeded generator (random.Random(seed)) that builds a fake subject: 40 concepts in 5 topics with prerequisite edges, 20 fake learners with a hidden true skill per concept and a hidden forgetting speed, and 60 days of fake events (answers with correctness drawn from the hidden state, realistic hour-of-day habits, some learners who skip days). Deterministic for a given seed. Expose generate_world(seed: int) -> World where World is a dataclass with concepts, edges, learners, events, and the hidden truth (so later simulations can score themselves against it).
5. sim/run_all.py: imports each module in the lab if it exists, runs its simulate() function if it has one, and prints a short table. For now it should print "no modules yet" without failing.

Branch name: feat/learner-lab-scaffold. Commit message: feat(learner-lab): add isolated lab package, contracts and fake-data generator
```

## A1. Event log and learner profile (I-01)

Branch: `feat/learner-lab-event-profile` (from main after A0 is merged)

```
[paste the rules block above]

Build backend/app/learner_lab/event_profile.py. This turns a list of Events into a LearnerProfile. It does not store anything.

Functions:
- build_profile(learner_id, events, now, params) -> LearnerProfile
  - active_hour_histogram: 24 buckets of the learner's local hours (pass tz_offset_minutes as an argument; the lab never guesses a timezone). Each event adds weight params.hour_decay ** age_in_days, then normalise to sum 1. Only count kinds "session_start", "answer", "recall", "revision_open".
  - median_latency_ms: median over answer events with latency, ignoring outliers beyond params.latency_cap_ms.
  - hint_rate: hints_used / answers over the last params.profile_window_days.
  - forgetting_speed: for each concept with at least two spaced answers, estimate how much accuracy drops per day between attempts; take the median; clamp to a sane range. If there is not enough data, return params.default_forgetting_speed and report confidence "low" in a separate return value or field.
  - preferred_session_minutes: median length of session_start to session_end pairs, clamped.
- summarise_profile(profile) -> str: one plain-English line a human can read, for example "Studies mostly 21:00 to 23:00, answers in about 8 s, uses hints on 12% of questions". No LLM.
- simulate() -> dict: uses sim.generate to build a world, builds each learner's profile, and compares forgetting_speed and the peak study hour to the hidden truth. Print mean absolute error and the share of learners whose peak hour is within one hour of the truth.

Add new fields to Params as needed (with comments). Success target to report: peak hour within one hour for at least 80 percent of fake learners that have 20 or more events. If it misses, say so honestly and print why.

Branch: feat/learner-lab-event-profile. Commit: feat(learner-lab): add event-to-profile builder with simulation
```

## A2. Prerequisite-aware mastery, rb-2 (I-02)

Branch: `feat/learner-lab-mastery-rb2`

```
[paste the rules block above]

Build backend/app/learner_lab/mastery_rb2.py.

Idea: the existing mastery model "rb-1" scores each concept from its own evidence only. rb-2 adds two things: (1) evidence about a concept's prerequisites slightly shifts its estimate when its own evidence is thin, and (2) mastery fades with time since last practice, at a rate that depends on the concept's stability.

Inputs: dict of concept_id -> ConceptState (the rb-1 style own-evidence value), a list of Edges, now, params.
Output: dict of concept_id -> ConceptState (rb-2 values) plus a per-concept "explain" dict saying how much each part contributed.

Algorithm (keep it simple and documented in the module docstring):
1. Use only edges with relation PREREQUISITE_OF, DEPENDS_ON, IS_A, PART_OF. Direction: prerequisite is the "from" for PREREQUISITE_OF; flip for DEPENDS_ON.
2. Process concepts in topological order (detect cycles; break them at the weakest edge and record that in explain, never crash).
3. prerequisite_signal(c) = confidence-weighted mean of the (already rb-2) mastery of its prerequisites, weighted by edge text_confidence.
4. lift = params.prereq_weight * (1 - own_confidence) * (prerequisite_signal - 0.5). The less own evidence a concept has, the more the prerequisites matter. Clamp the result to [0, 1].
5. forgetting: effective = prior + (lifted - prior) * exp(-days_since_last_seen / stability_days) where prior = 0.5 (same prior as rb-1). Concepts never seen stay at the prior with confidence 0.
6. Never let rb-2 raise a concept to a "PROFICIENT" or "STRONG" level on prerequisite signal alone: cap the lift so mastery from lift alone stays below params.lift_cap.
7. Return explain["own"], explain["prereq_lift"], explain["forgetting_drop"].

simulate(): use the fake world. Hide a random 30 percent of each learner's answers as the "future". Predict the correctness of those answers using (a) rb-1 style own evidence only and (b) rb-2. Report accuracy and log-loss for both, plus a baseline that always says 0.5. Print honestly, even if rb-2 does not beat rb-1.

Branch: feat/learner-lab-mastery-rb2. Commit: feat(learner-lab): add rb-2 prerequisite-aware mastery with forgetting
```

## A3. Root-cause diagnosis (I-03)

Branch: `feat/learner-lab-diagnosis`

```
[paste the rules block above]

Build backend/app/learner_lab/diagnosis.py. Depends on contracts.py and (for the mastery numbers) just takes a dict of ConceptState as input. Do not import mastery_rb2 if it is not merged yet.

Idea: when a learner fails or struggles with concept C, find which prerequisite is the most likely root cause.

Function: diagnose(concept_id, states, edges, now, params, top_k=3) -> list[Suspect]
Suspect (frozen dataclass): concept_id, suspicion (float), path (tuple of concept ids from suspect to C), reason (short string built from numbers, no LLM).

suspicion(P) = (1 - mastery(P)) * edge_chain_confidence(P -> C) * recency_decay(P)
- edge_chain_confidence: product of text_confidence along the strongest prerequisite path from P to C, with params.hop_decay applied per extra hop. Search at most params.max_hops hops.
- recency_decay(P): 1.0 if P was practiced within params.fresh_days; otherwise decays smoothly (the longer since practice, the more suspicious). Never-seen concepts get params.unseen_suspicion.
- Ignore suspects whose mastery is above params.fine_mastery.
- Return the top_k by suspicion, ties broken by shorter path then concept_id (deterministic).

simulate(): in the fake world, we know the hidden truth: for some learners we plant a root cause (one prerequisite the learner truly does not know) and then generate failures on its descendants. Run diagnose on each failed descendant and report top-1 and top-3 hit rate against the planted root cause. Compare with two baselines: (a) "pick the lowest-mastery prerequisite" and (b) "pick a random prerequisite". Print all three.

Branch: feat/learner-lab-diagnosis. Commit: feat(learner-lab): add root-cause diagnosis over prerequisite paths
```

## A4. Elo difficulty and ability (I-15)

Branch: `feat/learner-lab-elo`

```
[paste the rules block above]

Build backend/app/learner_lab/elo.py.

Idea: each question has a difficulty rating and each learner has an ability rating per topic. After every answer both move, like chess ratings. This gives difficulty from real use, not from the LLM's guess.

Functions:
- expected(ability, difficulty) -> float: logistic, 1 / (1 + 10 ** ((difficulty - ability) / params.elo_scale)).
- update(ability, difficulty, correct, answers_so_far_for_item, answers_so_far_for_learner, params) -> (new_ability, new_difficulty). Use a K factor that starts high and shrinks with the number of answers (params.k_start, params.k_min, params.k_decay_answers). Hint use reduces the credit for a correct answer (params.hint_credit_penalty). Keep rating drift bounded.
- run_events(events, initial_difficulty_by_item, params) -> (ability_by_learner_topic, difficulty_by_item). Events are processed in time order; ties by learner id then item id (deterministic).
- pick_next(ability, candidates, target_success, params) -> item id: choose the candidate whose expected success is closest to params.target_success (default 0.75, the "desirable difficulty" zone).
- simulate(): in the fake world, items have a hidden true difficulty. Run the Elo on the events and report the rank correlation (Spearman, implement it yourself with the standard library) between learned and true difficulty, as a function of answers per item (10, 30, 100). Also report how often pick_next lands within 0.1 of the target success rate against the hidden truth.

Branch: feat/learner-lab-elo. Commit: feat(learner-lab): add Elo difficulty and ability ratings
```

## A5. Try-first gating (I-21)

Branch: `feat/learner-lab-try-first`

```
[paste the rules block above]

Build backend/app/learner_lab/try_first.py.

Idea: before the tutor gives the full explanation, ask the learner to try first, and give hints in levels. How strict to be depends on the learner and the situation, so the tutor does not become an answer machine. Research shows tutors that give answers straight away reduce learning.

Define HintLevel as an enum: ASK_TO_TRY, NUDGE, HINT, WORKED_STEP, FULL_ANSWER.

Function: decide(situation, profile, params) -> Decision
- situation (frozen dataclass): concept_mastery (float | None), concept_confidence, attempts_this_question (int), seconds_since_question (float), hints_already (int), is_exam_mode (bool), learner_asked_for_answer (bool, true if they explicitly demand the answer), is_doubt_popup (bool).
- profile: LearnerProfile from contracts.
- Decision: level (HintLevel), reason (short string), allow_skip (bool).

Rules (write them as a small ordered list of readable rules, first match wins, and document each in the docstring):
1. Exam mode: never go past NUDGE.
2. Doubt popup (the learner already selected text and asked): skip ASK_TO_TRY, start at NUDGE or HINT depending on mastery.
3. Brand new question, no attempts: ASK_TO_TRY, unless mastery is below params.struggle_mastery and hint_rate is high, then NUDGE.
4. Each failed attempt moves one level up, never more than one level at a time.
5. If the learner has explicitly asked for the answer twice (hints_already >= params.max_hints_before_answer), allow FULL_ANSWER, and allow_skip is always true so the learner is never trapped. Respect autonomy: this is a nudge toward trying, not a lock.
6. If seconds_since_question is longer than params.stuck_seconds, move up one level.

Also provide render_instruction(decision) -> str: a short instruction line that a prompt template could include (for example "Do not reveal the answer. Ask one guiding question."). No LLM calls.

simulate(): in the fake world, model learners who succeed more often after a hint if they tried first (put a documented assumption in the generator, clearly labelled as an assumption, not evidence). Compare average simulated learning gain for three policies: always full answer, always ask-to-try first, and this policy. Print the table and say plainly that this only shows the policy behaves sensibly under the stated assumption, not that it improves real learning.

Branch: feat/learner-lab-try-first. Commit: feat(learner-lab): add try-first hint-level policy
```

## A6. Time-budgeted revision map (I-31)

Branch: `feat/learner-lab-revision-budget`

```
[paste the rules block above]

Build backend/app/learner_lab/revision_budget.py.

Idea: "I have 45 minutes before the exam. What should I revise?" Pick the set of concepts that gives the most expected score for the time available, using the knowledge graph so that revising one concept also covers its close neighbours.

Inputs: concepts with importance (0 to 1), predicted_recall (0 to 1), minutes_to_revise (float); edges with text_confidence; a budget in minutes; params.
Output: Selection (frozen dataclass): ordered list of concept ids, total_minutes, expected_gain, per-pick marginal_gain, and a plain reason string per pick.

Algorithm (document in the docstring):
1. weight(c) = importance(c) * (1 - predicted_recall(c)). This is how much a concept is worth revising.
2. cover(c, S): how well set S covers concept c. If c is in S, 1.0. Otherwise the best over picks s in S of params.hop_coverage ** hops(s, c) * edge_chain_confidence, with hops limited to params.max_hops; 0 if unreachable.
3. objective f(S) = sum over c of weight(c) * cover(c, S). This is monotone and submodular.
4. Greedy: repeatedly add the concept with the highest marginal_gain / minutes_to_revise that still fits in the budget. Also compare against the single best-fitting item and return whichever is better (the standard fix that keeps the (1 - 1/e) / 2 style guarantee for knapsack-constrained greedy). Deterministic tie-breaking by concept id.
5. Order the final picks so that prerequisites come before the concepts that depend on them where possible.

Also implement these baselines in the same file: random_pick, highest_importance, lowest_mastery (lowest predicted_recall).

simulate(): in the fake world, define the "true exam" as a sample of concepts with the hidden true recall. Score = total hidden recall over exam concepts after revising the chosen set (revising a picked concept lifts its hidden recall to 0.95; covered neighbours lift by the hidden coverage). Compare the four methods for budgets of 15, 30, 45, 90 minutes over many seeds and print the mean score with a simple standard error. Do not claim novelty; just report the numbers honestly.

Branch: feat/learner-lab-revision-budget. Commit: feat(learner-lab): add time-budgeted revision selection with baselines
```

## A7. Habit-window nudge scheduler (I-33)

Branch: `feat/learner-lab-nudges`

```
[paste the rules block above]

Build backend/app/learner_lab/nudges.py.

Idea: send a study reminder at the time the learner usually studies, not at a fixed time, and back off when they ignore us. No dark patterns: a hard daily cap, quiet hours, and an easy way to turn it all off.

Functions:
- best_window(profile, now_local, params) -> Window | None: from the LearnerProfile active_hour_histogram, find the best contiguous window (length params.window_hours) and return its start hour and strength. Return None when the profile is too flat or has too little data (params.min_profile_strength).
- should_send(history, profile, now_local, due_work, params) -> NudgeDecision
  - history: list of past nudges with sent_at, opened (bool), acted (bool).
  - due_work: number of items due (reviews, weak concepts). No nudge when nothing is due.
  - Rules: not inside quiet hours; at most params.max_per_day and params.max_per_week; minimum gap params.min_gap_hours; send only if now is within the learner's best window (or up to params.window_slack_minutes before its start); back off exponentially after consecutive ignored nudges (params.backoff_base ** ignored_streak days), and stop entirely after params.max_ignored_streak ignored nudges until the learner opens the app on their own.
  - NudgeDecision: send (bool), reason (string that says exactly which rule decided), next_check_at (datetime | None).
- compose_text(due_work_summary) -> str: short, factual text such as "3 cards are due. About 4 minutes." No guilt, no streak shaming, no fake urgency.

simulate(): in the fake world, learners have hidden habit hours and a hidden annoyance threshold (they stop opening nudges if they get too many). Compare three schedulers over 60 days: fixed time at 18:00 every day, random hour, and this scheduler. Report open rate, number of nudges per week, and the share of learners who "churn" because of annoyance. Print honestly.

Branch: feat/learner-lab-nudges. Commit: feat(learner-lab): add habit-window nudge scheduler with caps and backoff
```

## A8. Dual-evidence edge confidence (I-40)

Branch: `feat/learner-lab-edge-confidence`

```
[paste the rules block above]

Build backend/app/learner_lab/edge_confidence.py.

Idea: a knowledge-graph link such as "A is needed for B" starts with a confidence from the text (the LLM and quote check). Then real learner behaviour confirms or weakens it: if learners who know A tend to do better on B than learners who do not, the link gets more trustworthy. Every link therefore carries two pieces of evidence: the source quote and what learners actually did.

Functions:
- learner_evidence(edge, outcomes) -> EdgeEvidence
  - outcomes: per learner, mastery or correctness on A and on B (a small dataclass defined here: learner_id, a_mastery, b_correct_rate, n_b_answers).
  - Compute the difference in B success between learners with high A and low A (thresholds in params), with a minimum number of learners (params.min_learners) and a minimum answers per learner; return effect size, n, and a "direction" (supports, contradicts, uninformative).
  - Use a simple, honest statistic (difference in means with a standard error computed by hand; no scipy). Report uncertainty.
- combine(text_confidence, evidence, params) -> EdgeConfidence
  - Work in log-odds: logit(final) = logit(text_confidence) + params.learner_weight * shrunk_effect, where shrunk_effect is the effect size shrunk toward zero when n is small. Never let learner evidence alone push a confident text edge below params.floor, and never let it alone create a confident edge from nothing (cap the upward move at params.max_boost).
  - EdgeConfidence: text, learner, final, n_learners, label ("text only", "confirmed by learners", "disputed by learners"), and a human-readable one-line explanation.
- flag_review_queue(edges_with_confidence, params) -> list: edges whose text confidence is high but learners contradict, or whose text confidence is low but learners strongly support. These go to a human review list (do not auto-delete anything).

simulate(): in the fake world, hide a set of true prerequisite edges and add some wrong edges (planted false links with plausible text confidence). Run text-only versus text-plus-learner combined with 10, 30 and 100 learners. Report precision and recall at a fixed threshold, and the area under the ROC curve (compute by hand). Also report how many of the planted wrong edges are caught in the review queue. State clearly that this is simulated data and says nothing yet about real learners.

Branch: feat/learner-lab-edge-confidence. Commit: feat(learner-lab): add dual-evidence edge confidence with review queue
```

## A9. Run everything and write the report

Branch: `feat/learner-lab-report` (after A1 to A8 are merged)

```
[paste the rules block above]

Update sim/run_all.py so it runs every module's simulate() in a fixed order with a fixed seed, and writes sim/report.md with: one section per idea, the numbers, a one-line honest verdict each ("beats baseline", "ties baseline", "worse than baseline"), and a short "what to try next" list. Update README.md's status table. Add a --seed option and a --fast option (fewer learners) for quick runs.

Do not change any algorithm. If a simulation shows an idea does not beat its baseline, say so in the report; do not tune the fake data to make it pass.

Commit: docs(learner-lab): add combined simulation runner and report
```

**Your decision after A9:** read `sim/report.md`. Only the ideas that beat or match their baselines go on to Stage B. Be careful: fake data can only prove the code works as designed, not that it helps real learners. The real proof comes from the small pilot in Stage B.

---

# STAGE B: integrate later (one idea per branch, in this order)

Do not start Stage B until Stage A is merged. Each integration prompt uses the same rules, except these differ:
- You may now edit other parts of the app, but only the files each prompt names.
- Everything is behind a feature flag (`LEARNER_LAB_ENABLED`, default off) read from settings. Never read `.env`; only add the flag name and default to the settings class and `.env.example`.
- The lab package stays pure. All database access lives in a new adapter folder: `backend/app/learner_lab_adapters/` (repositories, services, routes). The lab never imports the adapters.
- Now write tests: a handful of focused tests per integration, using the real test setup. Also run `pytest -m "not live"`, `alembic heads` (must show exactly one head), and the OpenAPI export if the repo has one. If the frontend changes, run `npm run lint` and `npx tsc --noEmit`.
- Keep the API envelope and the rule that a resource the user does not own returns 404.

## B1. Event log (needs the database)

Branch: `feat/learner-event-log`

```
Read CLAUDE.md and docs/WORKFLOW.md and follow them.

Integrate I-01 from backend/app/learner_lab (read contracts.py and event_profile.py first).

1. New table learner_events (Alembic migration, exactly one head): id, user_id (FK, indexed), subject_id (nullable), concept_id (nullable), kind, source, correct (nullable), latency_ms, difficulty, hints_used, created_at (indexed with user_id). Never store free text from the learner here (no questions, no answers). Add an index for (user_id, created_at).
2. adapters: repository + service with record_event(user_id, ...) and load_events(user_id, since). A tiny helper maps DB rows to learner_lab.contracts.Event.
3. Record events from the existing places, one line each, wrapped so a failure never breaks the main request: quiz answer, flashcard review, tutor hint request, doubt popup opened, revision studio recall, session start and end (frontend sends a lightweight POST /learner/events/batch every 30 seconds and on page hide; validate kinds with a whitelist; rate-limit).
4. GET /learner/profile returns the summarised profile from event_profile.build_profile. Settings page gets a small "What Axonweave learned about how you study" card showing the summary line, with a "Delete my study history" button (DELETE /learner/events, hard delete) and a switch "Learn from how I study" that stops recording when off. Privacy first: default is on only after a one-time consent card; document what is stored in docs/LEARNER_LAB.md.
5. Everything behind LEARNER_LAB_ENABLED.
6. Tests: events are owner-scoped (404 for others), delete removes all, switch off records nothing.
```

## B2. Mastery rb-2 (shadow mode first)

Branch: `feat/mastery-rb2`

```
Integrate I-02. Read learner_lab/mastery_rb2.py and backend/app/knowledge/mastery.py first.

Run rb-2 in SHADOW MODE: compute it next to rb-1 and store it, but do not change anything the learner sees. Add a column or small table for rb2 scores, a method version string "rb-2" next to the existing "rb-1", and a debug endpoint (owner only) that returns both side by side with the explain parts. After one week of real use, compare rb-1 and rb-2 prediction of the next answers using learner_events and report in docs/LEARNER_LAB.md. Switching the UI to rb-2 is a separate, later decision. Tests: owner scoping, rb-1 untouched, cycle in graph does not crash.
```

## B3. Root-cause diagnosis in the tutor and Revision Studio

Branch: `feat/root-cause-diagnosis`

```
Integrate I-03. After a learner fails a question or marks "Forgot" in Revision Studio on concept C, call diagnose(C, ...) and show, only when the top suspicion is above a threshold, a single quiet line: "This may be shaky because of [concept]. Revise it first?" with a button that opens that concept's note board or a short quiz. Never auto-redirect. Log the suggestion and whether the learner accepted it as learner_events (kind "doubt" or a new kind added to the whitelist). Tests: no suggestion when no strong suspect; owner scoping.
```

## B4. Time-budgeted revision map

Branch: `feat/revision-budget-map`

```
Integrate I-31 into Revision Studio. Add a "I have [15/30/45/90] minutes" control to the subject overview. Build inputs from real data: importance from graph degree plus document coverage, predicted_recall from mastery (rb-1 or rb-2 if available), minutes_to_revise from a simple per-concept estimate (note count times a constant from Params). Show the chosen path as a numbered route over the sticky-note map, with the reason line under each pick and the expected gain. Add a "Why these?" popover. Tests: respects the budget, deterministic output.
```

## B5. Try-first in the tutor

Branch: `feat/tutor-try-first`

```
Integrate I-21. In the AI tutor, when the learner asks a question that is a practice question or a study question, call try_first.decide with the real situation and include render_instruction(decision) in the prompt template. In the doubt popup, use the doubt rule. Add a small "Show me the answer" link that is always visible after the first nudge (the learner is never locked out) and make the setting "Ask me to try first" available in settings (on / light / off). Log hint level use as learner_events. Tests: exam mode never gives the full answer; skip link always present.
```

## B6. Elo difficulty

Branch: `feat/elo-difficulty`

```
Integrate I-15. Store item difficulty and per-topic learner ability (tables with Alembic migration, one head). Update after each answer inside the existing answer-recording path, wrapped so failures cannot block the answer. Use the ratings to choose the next quiz question (pick_next) for the "adaptive" quiz mode only. Tests: ratings move in the right direction; no change when the flag is off.
```

## B7. Nudges

Branch: `feat/habit-nudges`

```
Integrate I-33. Add a Celery beat task that runs hourly, builds due_work from FSRS reviews due and weak concepts, calls should_send per opted-in learner, and sends via the existing notification channel only (if there is none, create an in-app notification list and stop there; do not add email or push yet). Opt-in only, default off, with clear settings (on/off, quiet hours, max per day) and a one-tap "stop reminders". Record nudge sent, opened and acted in a table. Tests: caps, quiet hours, backoff, opt-out.
```

## B8. Edge confidence

Branch: `feat/edge-confidence`

```
Integrate I-40. Add columns on the concept link table for learner_confidence, final_confidence and an evidence label (Alembic, one head). Add a nightly Celery job that recomputes them from learner_events and mastery with the min-learner rule, and fills a review queue. Show the label on the link detail ("confirmed by 34 learners") and add a small owner-only review list. Never auto-delete or auto-hide a link. Tests: low n gives "text only"; contradiction flagged.
```

---

## Order and merge discipline

1. A0, A1, A2, A3, A4, A5, A6, A7, A8, A9 (each on its own branch; merge after green CI).
2. Read `sim/report.md`, then decide what goes to Stage B.
3. B1 first (everything else needs the event log), then B2 to B8 in any order that you and the second developer agree on.
4. After each stage, open a pull request with the description ending:
   `🤖 Generated with [Claude Code](https://claude.com/claude-code)`
   `https://claude.ai/code/session_011QXJjhwdAYw66qzyat2CWr`

## Honest limits

- Stage A proves the code behaves as designed on fake data. It does not prove learners learn more.
- Any claim about "better than other tools" needs a small pilot (about 20 learners, a delayed quiz after 7 days, with and without the features). Plan that after B1 has collected real data.
- Several ideas use well-known techniques (Elo ratings, spaced repetition, greedy coverage). The novelty is in combining them over a source-grounded graph. Do a related-work check before you write any novelty claim in a report or paper.
