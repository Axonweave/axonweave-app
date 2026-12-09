"use client";

import { useState } from "react";
import { Button } from "@/components/ui/button";
import { useFlags } from "../shared/use-flags";
import { useEnergy } from "../learner-model/use-energy";
import { useExamWeek } from "../planning/use-exam-week";
import { useAttention } from "../usage-signals/use-attention";
import { learnerLabApi, type LearnerLabPlan } from "@/lib/api/intelligence/learner-lab";

const CHOICES = [10, 20, 30, 60];

/** The listed choice closest to a suggested length, or undefined when there is no suggestion. */
function nearest(minutes: number | undefined): number | undefined {
  if (!minutes) return undefined;
  return CHOICES.reduce((a, b) => (Math.abs(b - minutes) < Math.abs(a - minutes) ? b : a));
}

/** "I have N minutes": what to revise in that time, from what you have practised. Read-only; it
 *  does not schedule anything. Hidden unless the server has Learner Lab switched on. */
export function RevisionPlanCard({ subjectId }: { subjectId: string }) {
  const { isOn } = useFlags();
  const attention = useAttention();
  const energy = useEnergy();
  const examWeek = useExamWeek();
  const [chosen, setChosen] = useState<number | null>(null);
  // Until the learner picks, start from the piece length that suits their focus history.
  const minutes =
    chosen ??
    nearest(
      examWeek?.active
        ? examWeek.suggested_minutes
        : (attention?.chunk_minutes ?? 20) * (energy?.minutes_factor ?? 1),
    ) ??
    20;
  const [plan, setPlan] = useState<LearnerLabPlan | null>(null);
  const [busy, setBusy] = useState(false);
  const [failed, setFailed] = useState(false);

  if (!isOn("learner_lab.revision_plan")) return null;

  async function run() {
    setBusy(true);
    setFailed(false);
    try {
      setPlan(await learnerLabApi.revisionPlan(subjectId, minutes));
    } catch {
      setFailed(true);
    } finally {
      setBusy(false);
    }
  }

  return (
    <section
      className="border-border space-y-3 rounded-lg border p-4"
      aria-labelledby="revision-plan-title"
    >
      <h2 id="revision-plan-title" className="text-base font-semibold">
        Short on time?
      </h2>
      <div className="flex flex-wrap items-center gap-2">
        <label htmlFor="revision-plan-minutes" className="text-sm">
          I have
        </label>
        <select
          id="revision-plan-minutes"
          className="border-input bg-background rounded-md border px-2 py-1 text-sm"
          value={minutes}
          onChange={(e) => setChosen(Number(e.target.value))}
        >
          {CHOICES.map((m) => (
            <option key={m} value={m}>
              {m} minutes
            </option>
          ))}
        </select>
        <Button type="button" size="sm" disabled={busy} onClick={() => void run()}>
          {busy ? "Planning…" : "Plan my revision"}
        </Button>
      </div>
      {failed ? <p className="text-destructive text-sm">Could not make a plan.</p> : null}
      {plan ? (
        plan.items.length === 0 ? (
          <p className="text-sm">
            Nothing to revise yet. Practise some concepts first, then come back.
          </p>
        ) : (
          <div className="space-y-1 text-sm">
            <ol className="list-decimal space-y-1 pl-5">
              {plan.items.map((i) => (
                <li key={i.concept_id}>
                  <span className="font-medium">{i.name}</span>{" "}
                  <span className="text-muted-foreground">
                    about {Math.round(i.minutes)} min · you would recall it{" "}
                    {Math.round(i.predicted_recall * 100)}% today
                  </span>
                  {i.why ? (
                    <span className="text-muted-foreground block text-xs">{i.why}</span>
                  ) : null}
                </li>
              ))}
            </ol>
            <p className="text-muted-foreground text-xs">
              About {Math.round(plan.total_minutes)} of your {plan.budget_minutes} minutes. This is
              a suggestion; nothing is scheduled.
            </p>
          </div>
        )
      ) : null}
    </section>
  );
}
