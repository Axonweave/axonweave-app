"""Runs every Learner Lab module's `simulate()` in a fixed order with a fixed seed, prints a short
table and writes `sim/report.md` (one section per idea: the numbers, a one-line honest verdict and
what to try next).

Usage, from backend/:
    python -m app.intelligence.learner_lab.sim.run_all [--seed N] [--fast] [--no-report]

--seed N     seed for the fake world and every random draw (default 1).
--fast       fewer fake learners, worlds and repeats, for a quick run.
--no-report  print only; do not write report.md.

A module that does not exist yet, or has no `simulate()`, is skipped; a module that fails is
reported as failed and the rest still run. Verdicts are read from the numbers a simulation returns
and compare it with its baseline. Nothing here changes an algorithm or tunes the fake data.
"""

from __future__ import annotations

import argparse
import contextlib
import importlib
import importlib.util
import io
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

# (module name, idea id, title) in build order
MODULES: tuple[tuple[str, str, str], ...] = (
    ("event_profile", "I-01", "Event log to learner profile"),
    ("mastery_rb2", "I-02", "Prerequisite-aware mastery (rb-2)"),
    ("diagnosis", "I-03", "Root-cause diagnosis"),
    ("elo", "I-15", "Elo difficulty and ability"),
    ("try_first", "I-21", "Try-first hint policy"),
    ("revision_budget", "I-31", "Time-budgeted revision map"),
    ("nudges", "I-33", "Habit-window nudges"),
    ("edge_confidence", "I-40", "Dual-evidence edge confidence"),
)
PACKAGE = "app.intelligence.learner_lab.core"
REPORT_PATH = Path(__file__).with_name("report.md")
DEFAULT_SEED = 1

# How far ahead counts as "beats" and how close counts as "ties" (reporting thresholds only).
LOSS_MARGIN = 0.005  # log-loss
RATE_MARGIN = 0.02  # shares and accuracies, as fractions
SCORE_MARGIN = 0.1  # exam-score points
GAIN_MARGIN = 0.02  # learning-gain points
AUC_MARGIN = 0.02
ELO_RANK_TARGET = 0.9  # Spearman expected at 30 answers per item

BEATS, TIES, WORSE, MIXED, FAILED = (
    "beats baseline",
    "ties baseline",
    "worse than baseline",
    "mixed",
    "failed",
)


@dataclass(frozen=True)
class Verdict:
    category: str
    line: str


def _compare(ours: float, best_other: float, margin: float) -> str:
    if ours > best_other + margin:
        return BEATS
    if ours < best_other - margin:
        return WORSE
    return TIES


def v_event_profile(r: dict[str, Any]) -> Verdict:
    met = bool(r["peak_target_met"])
    mae, base = float(r["forgetting_mae"]), float(r["forgetting_mae_if_always_default"])
    better = mae < base
    line = (
        f"peak hour within 1 h for {float(r['peak_share']):.0%} of learners "
        f"(target 80%, {'met' if met else 'missed'}); forgetting-speed error {mae:.3f} vs "
        f"{base:.3f} for a constant guess ({'better' if better else 'worse'})"
    )
    return Verdict(BEATS if met and better else MIXED if met or better else WORSE, line)


def v_mastery(r: dict[str, Any]) -> Verdict:
    own, new = float(r["own_loss"]), float(r["rb2_loss"])
    category = _compare(-new, -own, LOSS_MARGIN)
    return Verdict(
        category,
        f"log-loss {new:.3f} for rb-2 vs {own:.3f} for own evidence only "
        f"({int(r['hidden'])} hidden answers); accuracy is printed above",
    )


def v_diagnosis(r: dict[str, Any]) -> Verdict:
    top1, top3 = r["top1"], r["top3"]
    best1 = max(top1["random"], top1["lowest_mastery"])
    best3 = max(top3["random"], top3["lowest_mastery"])
    return Verdict(
        _compare(top1["diagnose"], best1, RATE_MARGIN),
        f"top-1 {top1['diagnose']:.1%} vs best baseline {best1:.1%}; top-3 "
        f"{top3['diagnose']:.1%} vs {best3:.1%} ({int(r['cases'])} cases)",
    )


def v_elo(r: dict[str, Any]) -> Verdict:
    rows = {int(k.split("_")[0]): v for k, v in r.items() if k.endswith("_answers_per_item")}
    sizes = sorted(rows)
    mid = rows[30] if 30 in rows else rows[sizes[len(sizes) // 2]]
    ahead = all(rows[n]["pick_within_0.1"] > rows[n]["random_within_0.1"] for n in sizes)
    level = BEATS if ahead and mid["spearman"] >= ELO_RANK_TARGET else TIES if ahead else WORSE
    last = rows[sizes[-1]]
    return Verdict(
        level,
        f"rank correlation with true difficulty {rows[sizes[0]]['spearman']:.2f} at "
        f"{sizes[0]} answers per item up to {last['spearman']:.2f} at {sizes[-1]}; picks land "
        f"near the target {last['pick_within_0.1']:.0%} vs {last['random_within_0.1']:.0%} for "
        f"random at {sizes[-1]}",
    )


def v_try_first(r: dict[str, Any]) -> Verdict:
    ours = float(r["try-first policy"])
    best = max(float(r["always full answer"]), float(r["always ask to try"]))
    return Verdict(
        _compare(ours, best, GAIN_MARGIN),
        f"mean simulated gain {ours:.3f} vs {best:.3f} for the best simple policy; the gains "
        "come from invented assumptions, so this shows sensible behaviour, not learning",
    )


def v_budget(r: dict[str, Any]) -> Verdict:
    rows = {int(k.split("_")[0]): v for k, v in r.items() if k.endswith("_min")}
    results = []
    gaps = []
    for budget in sorted(rows):
        others = {m: s for m, s in rows[budget].items() if m != "graph greedy"}
        gap = rows[budget]["graph greedy"] - max(others.values())
        gaps.append(f"{gap:+.2f} at {budget} min")
        results.append(_compare(gap, 0.0, SCORE_MARGIN))
    category = BEATS if all(c == BEATS for c in results) else WORSE if WORSE in results else TIES
    return Verdict(category, "score vs the best baseline: " + ", ".join(gaps))


def v_nudges(r: dict[str, Any]) -> Verdict:
    ours = r["habit-window"]
    others = [r["fixed 18:00"], r["random hour"]]
    best_open = max(o["open_rate"] for o in others)
    least_churn = min(o["churn"] for o in others)
    opens = _compare(ours["open_rate"], best_open, RATE_MARGIN)
    category = opens if ours["churn"] <= least_churn else MIXED if opens == BEATS else opens
    days = ours["mean_churn_day"]
    return Verdict(
        category,
        f"open rate {ours['open_rate']:.0%} vs {best_open:.0%}; {ours['per_week']:.1f} nudges a "
        f"week; churn {ours['churn']:.0%} vs {least_churn:.0%} (mean churn day {days}); churn "
        "depends on invented annoyance assumptions",
    )


def v_edge(r: dict[str, Any]) -> Verdict:
    top = max(int(k.split("_")[0]) for k in r if k.endswith("_text only"))
    text, both = r[f"{top}_text only"], r[f"{top}_text + learners"]
    queue = r[f"{top}_review_queue"]
    d_auc = both["auc"] - text["auc"]
    d_precision = both["precision"] - text["precision"]
    if d_auc >= AUC_MARGIN and d_precision >= -RATE_MARGIN:
        category = BEATS
    elif d_precision < -RATE_MARGIN and d_auc < AUC_MARGIN:
        category = WORSE
    else:
        category = TIES
    return Verdict(
        category,
        f"at {top} learners AUC {both['auc']:.2f} vs {text['auc']:.2f} for text only, "
        f"precision {both['precision']:.2f} vs {text['precision']:.2f}; the review queue caught "
        f"{queue['wrong_caught']} planted wrong links",
    )


VERDICTS: dict[str, Callable[[dict[str, Any]], Verdict]] = {
    "event_profile": v_event_profile,
    "mastery_rb2": v_mastery,
    "diagnosis": v_diagnosis,
    "elo": v_elo,
    "try_first": v_try_first,
    "revision_budget": v_budget,
    "nudges": v_nudges,
    "edge_confidence": v_edge,
}

# (what to try next when the idea beats its baseline, what to try next otherwise)
NEXT: dict[str, tuple[str, str]] = {
    "event_profile": (
        "Run it on real events once the event log exists (B1) and compare with what learners say.",
        "Fix the forgetting-speed estimate: it measures accuracy lost per day but the truth is a "
        "decay rate, and re-practice hides it. Try fitting a decay curve and score it by rank "
        "correlation, not only absolute error.",
    ),
    "mastery_rb2": (
        "Run it in shadow mode beside rb-1 on real answers (B2) before showing anything.",
        "Compare against the real rb-1, not the stand-in, and look at where prerequisites help "
        "(thin evidence) versus where they add noise.",
    ),
    "diagnosis": (
        "Check suggestions with real learners: do they accept the suggested prerequisite?",
        "Make the test discriminating before judging the idea: deeper graphs, more planted gaps, "
        "and report results by pool size. The pool averages about 3 prerequisites, so top-3 is "
        "nearly guaranteed.",
    ),
    "elo": (
        "Add item ids to the real event log and check the ratings on real answers (B6).",
        "Check ratings drift when learners improve over time, and try hint-aware scoring.",
    ),
    "try_first": (
        "Plan the pilot: a delayed quiz after 7 days, with and without the policy.",
        "Replace the invented gain model with pilot data before changing the policy.",
    ),
    "revision_budget": (
        "Check the picks against real revision times and exams in a small pilot.",
        "Try exams sampled independently of importance, and real per-concept revision times.",
    ),
    "nudges": (
        "Pilot with opt-in learners and watch opt-outs, not just opens.",
        "Recalibrate the annoyance model so churn does not saturate, and model opens from real "
        "data before trusting the comparison.",
    ),
    "edge_confidence": (
        "Run it nightly in review-only mode on real links (B8).",
        "Control for each learner's overall level (for example by comparing with the gap seen on "
        "unrelated pairs) before using learner evidence. Without it, shared ability makes every "
        "link look supported.",
    ),
}


def _load(name: str) -> Callable[..., Any] | None:
    """The module's simulate function, or None when the module or the function is missing."""
    if importlib.util.find_spec(f"{PACKAGE}.{name}") is None:
        return None
    module = importlib.import_module(f"{PACKAGE}.{name}")
    simulate = getattr(module, "simulate", None)
    return simulate if callable(simulate) else None


@dataclass(frozen=True)
class Outcome:
    name: str
    idea: str
    title: str
    verdict: Verdict | None  # None when the module is not built
    output: str


def run_module(name: str, idea: str, title: str, seed: int, fast: bool) -> Outcome:
    simulate = _load(name)
    if simulate is None:
        return Outcome(name, idea, title, None, "")
    buffer = io.StringIO()
    try:
        with contextlib.redirect_stdout(buffer):
            result = simulate(seed=seed, fast=fast)
        verdict = VERDICTS[name](result)
    except Exception as exc:  # report it, keep running the others
        verdict = Verdict(FAILED, f"{type(exc).__name__} while running or judging this module")
    return Outcome(name, idea, title, verdict, buffer.getvalue().rstrip())


def build_report(outcomes: Sequence[Outcome], seed: int, fast: bool) -> str:
    mode = "fast (fewer learners, worlds and repeats)" if fast else "full"
    lines = [
        "# Learner Lab simulation report",
        "",
        f"Seed {seed}, {mode} run. Every number comes from fake, seeded data generated by "
        "`sim/generate.py`. A simulation can show that code behaves as designed; it cannot show "
        "that real learners learn more. Generated by "
        "`python -m app.intelligence.learner_lab.sim.run_all`; "
        "do not edit by hand.",
        "",
        "| Idea | Module | Verdict |",
        "| --- | --- | --- |",
    ]
    for o in outcomes:
        lines.append(
            f"| {o.idea} | `{o.name}.py` | {o.verdict.category if o.verdict else 'not built'} |"
        )
    for o in outcomes:
        lines += ["", f"## {o.idea} {o.title}", ""]
        if o.verdict is None:
            lines.append("Not built yet.")
            continue
        lines += [
            f"**Verdict: {o.verdict.category}.** {o.verdict.line}.",
            "",
            "```",
            o.output,
            "```",
        ]
    lines += ["", "## What to try next", ""]
    for o in outcomes:
        if o.verdict is None or o.verdict.category == FAILED:
            continue
        when_good, otherwise = NEXT[o.name]
        lines.append(f"- **{o.idea}:** {when_good if o.verdict.category == BEATS else otherwise}")
    lines += [
        "",
        "Only the ideas that beat or match their baselines should go on to Stage B, and even "
        "those need a small real pilot (about 20 learners, a delayed quiz after 7 days, with "
        "and without the feature) before any claim about learning.",
        "",
    ]
    return "\n".join(lines)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run every Learner Lab simulation.")
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED, help="seed for the fake data")
    parser.add_argument("--fast", action="store_true", help="fewer learners, for a quick run")
    parser.add_argument("--no-report", action="store_true", help="do not write report.md")
    args = parser.parse_args(argv)

    outcomes: list[Outcome] = []
    for name, idea, title in MODULES:
        outcome = run_module(name, idea, title, args.seed, args.fast)
        if outcome.output:
            print(outcome.output)
            print()
        outcomes.append(outcome)

    built = [o for o in outcomes if o.verdict is not None]
    if not built:
        print("no modules yet")
        return 0
    width = max(len(o.name) for o in built)
    print(f"{'idea':<6} {'module':<{width}}  verdict")
    for o in built:
        assert o.verdict is not None
        print(f"{o.idea:<6} {o.name:<{width}}  {o.verdict.category}: {o.verdict.line}")
    if not args.no_report:
        REPORT_PATH.write_text(build_report(outcomes, args.seed, args.fast), encoding="utf-8")
        print(f"\nreport written to {REPORT_PATH.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
