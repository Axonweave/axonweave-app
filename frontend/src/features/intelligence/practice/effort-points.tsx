"use client";

import { useEffect, useState } from "react";
import { effortApi, type EffortPoints as Points } from "@/lib/api/intelligence/practice";
import { useFlags } from "../shared/use-flags";

/** Points for trying to recall and for returning to material after a break. Time spent and
 *  rereading earn nothing. Hidden while the feature is off. */
export function EffortPoints() {
  const { isOn } = useFlags();
  const on = isOn("practice.effort_rewards");
  const [data, setData] = useState<Points | null>(null);

  useEffect(() => {
    if (!on) return;
    let live = true;
    effortApi
      .get()
      .then((d) => {
        if (live) setData(d);
      })
      .catch(() => {});
    return () => {
      live = false;
    };
  }, [on]);

  if (!on || !data) return null;
  return (
    <section className="rounded-lg border p-4" aria-label="Effort points">
      <p className="text-sm font-medium">
        {data.today} effort points today
        {data.capped ? " (today's maximum, nice work)" : ""}
      </p>
      <p className="text-muted-foreground text-xs">
        {data.week} this week. Points come from recall attempts
        {data.spaced_today > 0 ? ` and ${data.spaced_today} spaced reviews today` : ""}, not time
        spent.
      </p>
    </section>
  );
}
