"use client";

import { useEffect, useState } from "react";
import { planningApi, type ReadinessForecast } from "@/lib/api/intelligence/planning";
import { useFlags } from "../shared/use-flags";

const pct = (x: number) => `${Math.round(x * 100)}%`;

/** Where you are likely to be on exam day, as a range, and today's target. A prediction from a few
 *  signals, not a promise. Hidden while the feature is off or no exam date is set. */
export function ReadinessCard() {
  const { isOn } = useFlags();
  const on = isOn("planning.readiness_forecast");
  const [rows, setRows] = useState<ReadinessForecast[]>([]);

  useEffect(() => {
    if (!on) return;
    let live = true;
    planningApi
      .forecast()
      .then((r) => {
        if (live) setRows(r);
      })
      .catch(() => {});
    return () => {
      live = false;
    };
  }, [on]);

  if (!on || rows.length === 0) return null;
  return (
    <section className="space-y-3 rounded-lg border p-4" aria-label="Exam readiness">
      <h2 className="text-base font-semibold">Exam readiness</h2>
      <ul className="space-y-3">
        {rows.map((r) => (
          <li key={r.subject_id} className="text-sm">
            <p className="font-medium">
              {r.subject}: {r.days_left} days left
            </p>
            <p>
              Between {pct(r.ready_low)} and {pct(r.ready_high)} of your {r.topics} topics ready on
              exam day.
            </p>
            {r.topics_to_fix > 0 ? (
              <p className="text-muted-foreground text-xs">
                Today&apos;s target: {r.target_topics_per_day} topic
                {r.target_topics_per_day === 1 ? "" : "s"} (about {r.target_minutes_per_day} min).
                {r.feasible
                  ? ""
                  : " That is a lot per day, so start soon or narrow what you cover."}
              </p>
            ) : (
              <p className="text-muted-foreground text-xs">Nothing extra needed right now.</p>
            )}
          </li>
        ))}
      </ul>
      <p className="text-muted-foreground text-xs">
        A prediction from a few signals, not a promise. It improves as you practise.
      </p>
    </section>
  );
}
