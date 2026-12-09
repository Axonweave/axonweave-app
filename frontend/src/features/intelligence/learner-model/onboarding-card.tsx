"use client";

import { useEffect, useState } from "react";
import { Button } from "@/components/ui/button";
import { useToast } from "@/hooks/use-toast";
import { learnerModelApi, type Onboarding } from "@/lib/api/intelligence/learner-model";
import { useFlags } from "../shared/use-flags";

const GOALS = [
  { value: "exam", label: "Pass an exam" },
  { value: "mastery", label: "Master the subject" },
  { value: "catch_up", label: "Catch up" },
  { value: "curiosity", label: "Curiosity" },
] as const;

type Goal = (typeof GOALS)[number]["value"];

/** Optional, editable answers: a goal, a preferred study time and exam dates. Hidden unless the
 *  feature is on. Skipping is always fine. */
export function OnboardingCard() {
  const { toast } = useToast();
  const { isOn } = useFlags();
  const on = isOn("learner_model.onboarding");
  const [data, setData] = useState<Onboarding | null>(null);
  const [goal, setGoal] = useState<Goal | "">("");
  const [start, setStart] = useState("");
  const [end, setEnd] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (!on) return;
    let live = true;
    learnerModelApi
      .onboarding()
      .then((d) => {
        if (!live) return;
        setData(d);
        setGoal(d.goal ?? "");
        setStart(d.preferred_start_hour?.toString() ?? "");
        setEnd(d.preferred_end_hour?.toString() ?? "");
      })
      .catch(() => {});
    return () => {
      live = false;
    };
  }, [on]);

  if (!on || !data) return null;

  async function run(action: () => Promise<Onboarding>, ok: string) {
    setBusy(true);
    try {
      setData(await action());
      toast({ title: ok });
    } catch {
      toast({ title: "Error", description: "Could not save.", variant: "destructive" });
    } finally {
      setBusy(false);
    }
  }

  const hours = start !== "" && end !== "";
  return (
    <section className="space-y-3 rounded-lg border p-4" aria-labelledby="onboarding-title">
      <div>
        <h2 id="onboarding-title" className="text-base font-semibold">
          Your study goals
        </h2>
        <p className="text-muted-foreground text-sm">
          Optional. These help plan your revision and can be changed any time.
        </p>
      </div>
      <label className="block text-sm">
        Main goal
        <select
          className="mt-1 block w-full rounded-md border bg-transparent p-2"
          value={goal}
          onChange={(e) => setGoal(e.target.value as Goal | "")}
        >
          <option value="">Not sure yet</option>
          {GOALS.map((g) => (
            <option key={g.value} value={g.value}>
              {g.label}
            </option>
          ))}
        </select>
      </label>
      <div className="flex gap-3">
        <label className="text-sm">
          Study from (hour, 0–23)
          <input
            type="number"
            min={0}
            max={23}
            className="mt-1 block w-28 rounded-md border bg-transparent p-2"
            value={start}
            onChange={(e) => setStart(e.target.value)}
          />
        </label>
        <label className="text-sm">
          until
          <input
            type="number"
            min={0}
            max={23}
            className="mt-1 block w-28 rounded-md border bg-transparent p-2"
            value={end}
            onChange={(e) => setEnd(e.target.value)}
          />
        </label>
      </div>
      {data.exams.length > 0 ? (
        <ul className="text-sm">
          {data.exams.map((x) => (
            <li key={x.subject_id} className="flex items-center justify-between py-1">
              <span>
                {x.subject_name}: {x.exam_date} ({x.days_left} days)
              </span>
              <Button
                type="button"
                size="sm"
                variant="ghost"
                disabled={busy}
                onClick={() =>
                  void run(() => learnerModelApi.setExam(x.subject_id, null), "Removed")
                }
              >
                Remove
              </Button>
            </li>
          ))}
        </ul>
      ) : null}
      <div className="flex gap-2">
        <Button
          type="button"
          disabled={busy || (start === "") !== (end === "")}
          onClick={() =>
            void run(
              () =>
                learnerModelApi.save({
                  goal: goal || null,
                  preferred_start_hour: hours ? Number(start) : null,
                  preferred_end_hour: hours ? Number(end) : null,
                }),
              "Saved",
            )
          }
        >
          Save
        </Button>
        {!data.answered ? (
          <Button
            type="button"
            variant="outline"
            disabled={busy}
            onClick={() => void run(() => learnerModelApi.skip(), "Skipped")}
          >
            Skip for now
          </Button>
        ) : null}
      </div>
    </section>
  );
}
