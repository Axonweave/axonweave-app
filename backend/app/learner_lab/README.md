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
python -m app.learner_lab.sim.run_all              # every module, seed 1, writes sim/report.md
python -m app.learner_lab.sim.run_all --seed 7     # another fake world
python -m app.learner_lab.sim.run_all --fast       # fewer learners, worlds and repeats
python -m app.learner_lab.sim.run_all --no-report  # print only
```

With Docker: `docker compose exec backend python -m app.learner_lab.sim.run_all`. A full run takes
under ten seconds. The report (`sim/report.md`) has one section per idea with the numbers, a one-line
verdict against its baseline and what to try next. Verdicts are reporting thresholds, not tuning:
the fake data is never adjusted to make an idea pass.

## Layout

- `contracts.py`: plain frozen dataclasses (`Event`, `Edge`, `ConceptState`, `LearnerProfile`, `Params`).
- `sim/generate.py`: `generate_world(seed)` builds a fake subject, learners and 60 days of events, plus the
  hidden truth the simulations score themselves against.
- `sim/run_all.py`: runs every module's `simulate()`, prints a short table and writes `sim/report.md`.

## Modules

Status: all eight are built. The verdict is from the default run (seed 1, see `sim/report.md`).

| Module | Idea | What it does | Status | Verdict (seed 1) |
| --- | --- | --- | --- | --- |
| `event_profile.py` | I-01 | Events to learner profile | built | mixed: peak hour right, forgetting speed worse than a constant |
| `mastery_rb2.py` | I-02 | Prerequisite-aware mastery with forgetting | built | beats baseline (small, log-loss) |
| `diagnosis.py` | I-03 | Root-cause diagnosis over prerequisite paths | built | ties baseline (weak test) |
| `elo.py` | I-15 | Difficulty and ability ratings | built | beats baseline |
| `try_first.py` | I-21 | Hint-level policy | built | beats baseline (invented assumptions) |
| `revision_budget.py` | I-31 | Time-budgeted revision selection | built | beats baseline |
| `nudges.py` | I-33 | Habit-window nudge scheduler | built | beats baseline (churn saturates) |
| `edge_confidence.py` | I-40 | Dual-evidence edge confidence | built | worse than baseline (ability confound) |

Simulations on fake data show that the code behaves as designed. They do not show that learners learn
more; that needs a real pilot.
