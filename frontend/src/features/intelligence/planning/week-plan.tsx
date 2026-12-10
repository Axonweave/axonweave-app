"use client";

import { useEffect, useState } from "react";
import { weekApi, type WeekPlan as Plan } from "@/lib/api/intelligence/planning";
import { useFlags } from "../shared/use-flags";

const CHOICES = [120, 210, 420];

/** A weekly plan with minutes per subject, from your exam dates and how many topics still need
 *  work. Read only; nothing is scheduled. Hidden while the feature is off or no exam is set. */
export function WeekPlan() {
  const { isOn } = useFlags();
  const on = isOn("planning.multi_subject");
  const [minutes, setMinutes] = useState(210);
  const [plan, setPlan] = useState<Plan | null>(null);

  useEffect(() => {
    if (!on) return;
    let live = true;
    weekApi
      .get(minutes)
      .then((p) => {
        if (live) setPlan(p);
      })
      .catch(() => {});
    return () => {
      live = false;
    };
  }, [on, minutes]);

  if (!on || !plan || plan.items.length === 0) return null;
  return (
    <section className="space-y-2 rounded-lg border p-4" aria-label="This week">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h2 className="text-base font-semibold">This week</h2>
        <label className="text-sm">
          <span className="sr-only">Minutes this week</span>
          <select
            className="border-input bg-background rounded-md border px-2 py-1 text-sm"
            value={minutes}
            onChange={(e) => setMinutes(Number(e.target.value))}
          >
            {CHOICES.map((m) => (
              <option key={m} value={m}>
                {Math.round(m / 60)} hours a week
              </option>
            ))}
          </select>
        </label>
      </div>
      <ul className="space-y-1 text-sm">
        {plan.items.map((i) => (
          <li key={i.subject_id}>
            <span className="font-medium">{i.subject}</span>: {i.minutes} min, about {i.topics}{" "}
            topic{i.topics === 1 ? "" : "s"} ({i.days_left} days to the exam)
          </li>
        ))}
      </ul>
      <p className="text-muted-foreground text-xs">
        A suggestion from your exam dates; nothing is scheduled.
      </p>
    </section>
  );
}
