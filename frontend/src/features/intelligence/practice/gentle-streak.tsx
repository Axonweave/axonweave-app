"use client";

import { useEffect, useState } from "react";
import { streakApi, type GentleStreak as Streak } from "@/lib/api/intelligence/practice";
import { useFlags } from "../shared/use-flags";

/** A calm line about today's goal. After missed days the goal is smaller and the wording is warm;
 *  there is no "streak lost" message and no countdown. Hidden while the feature is off. */
export function GentleStreak() {
  const { isOn } = useFlags();
  const on = isOn("practice.streak_recovery");
  const [data, setData] = useState<Streak | null>(null);

  useEffect(() => {
    if (!on) return;
    let live = true;
    streakApi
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
    <section className="rounded-lg border p-4" aria-label="Today's goal">
      <p className="text-sm font-medium">{data.message}</p>
      {data.rhythm_days > 1 ? (
        <p className="text-muted-foreground text-xs">
          {data.rhythm_days} days in a row, rest days included.
        </p>
      ) : null}
    </section>
  );
}
