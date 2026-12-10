"use client";

import { useEffect, useState } from "react";
import { reportApi, type WeeklyReport as Report } from "@/lib/api/intelligence/experience";
import { useFlags } from "../shared/use-flags";

const pct = (x: number | null) => (x === null ? "no answers yet" : `${Math.round(x * 100)}%`);
const hour = (h: number) => `${String(h).padStart(2, "0")}:00`;

/** Your week against your own last week: strongest and weakest topics, best study times, what
 *  changed and one suggestion. Only you see it; it is not sent anywhere. */
export function WeeklyReport() {
  const { isOn } = useFlags();
  const on = isOn("experience.weekly_report");
  const [r, setR] = useState<Report | null>(null);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    if (!on) return;
    let live = true;
    reportApi
      .get()
      .then((d) => {
        if (live) setR(d);
      })
      .catch(() => {
        if (live) setFailed(true);
      });
    return () => {
      live = false;
    };
  }, [on]);

  if (!on) {
    return <p className="text-muted-foreground text-sm">The weekly report is not switched on.</p>;
  }
  if (failed) return <p className="text-destructive text-sm">Could not load your report.</p>;
  if (!r) return <p className="text-muted-foreground text-sm">Loading…</p>;
  return (
    <div className="space-y-4 text-sm">
      <section className="space-y-1">
        <h2 className="text-lg font-semibold">This week</h2>
        <p>
          {r.answers} answers on {r.days_active} day{r.days_active === 1 ? "" : "s"}; accuracy{" "}
          {pct(r.accuracy)} (last week {pct(r.prev_accuracy)}, {r.prev_answers} answers).
        </p>
        {r.best_hours.length > 0 ? (
          <p>Most active around {r.best_hours.map(hour).join(" and ")}.</p>
        ) : null}
      </section>
      <section className="space-y-1">
        <h2 className="text-lg font-semibold">Topics</h2>
        <p>Strongest: {r.strongest.length ? r.strongest.join(", ") : "not enough practice yet"}.</p>
        <p>Needs attention: {r.weakest.length ? r.weakest.join(", ") : "nothing assessed yet"}.</p>
      </section>
      {r.changes.length > 0 ? (
        <section className="space-y-1">
          <h2 className="text-lg font-semibold">What changed</h2>
          <ul className="list-disc pl-5">
            {r.changes.map((c) => (
              <li key={c}>{c}</li>
            ))}
          </ul>
        </section>
      ) : null}
      <section className="space-y-1">
        <h2 className="text-lg font-semibold">One suggestion</h2>
        <p>{r.suggestion}</p>
      </section>
    </div>
  );
}
