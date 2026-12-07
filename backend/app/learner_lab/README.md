# Learner Lab

A self-contained place to build and judge learner-intelligence ideas **before** they touch the real
app. Each idea is a pure function plus a simulation that tests it on fake, seeded data. Stage B (later,
behind a feature flag) connects the ideas that earn it to the database and endpoints. Plan and prompts:
`docs/LEARNER_LAB_PROMPTS.md`.

## The isolation rule

Nothing in this package imports from the rest of `backend/app`: no database, models, services, settings,
FastAPI, Celery or LLM. Standard library only. No network calls. Algorithms are pure (same input, same
output), take "now" as an argument and never call `datetime.now()`. Every tunable number lives in
`Params` in `contracts.py`.

## Run the simulations

From `backend/`:

```bash
python -m app.learner_lab.sim.run_all
```

With Docker: `docker compose exec backend python -m app.learner_lab.sim.run_all`.

## Layout

- `contracts.py`: plain frozen dataclasses (`Event`, `Edge`, `ConceptState`, `LearnerProfile`, `Params`).
- `sim/generate.py`: `generate_world(seed)` builds a fake subject, learners and 60 days of events, plus the
  hidden truth the simulations score themselves against.
- `sim/run_all.py`: runs every module's `simulate()` and prints a short table.

## Modules

| Module | Idea | What it does | Status |
| --- | --- | --- | --- |
| `event_profile.py` | I-01 | Events to learner profile | not built |
| `mastery_rb2.py` | I-02 | Prerequisite-aware mastery with forgetting | not built |
| `diagnosis.py` | I-03 | Root-cause diagnosis over prerequisite paths | not built |
| `elo.py` | I-15 | Difficulty and ability ratings | not built |
| `try_first.py` | I-21 | Hint-level policy | not built |
| `revision_budget.py` | I-31 | Time-budgeted revision selection | not built |
| `nudges.py` | I-33 | Habit-window nudge scheduler | not built |
| `edge_confidence.py` | I-40 | Dual-evidence edge confidence | not built |

Simulations on fake data show that the code behaves as designed. They do not show that learners learn
more; that needs a real pilot.
