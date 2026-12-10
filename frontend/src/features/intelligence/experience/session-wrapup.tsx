"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { wrapupApi, type Wrapup } from "@/lib/api/intelligence/experience";
import { useFlags } from "../shared/use-flags";

/** What you did in your latest session, your strongest moment, and a next step. Hidden while the
 *  feature is off or when the session was too short to say anything useful. */
export function SessionWrapup() {
  const { isOn } = useFlags();
  const on = isOn("experience.session_wrapup");
  const [data, setData] = useState<Wrapup | null>(null);

  useEffect(() => {
    if (!on) return;
    let live = true;
    wrapupApi
      .get()
      .then((d) => {
        if (live) setData(d);
      })
      .catch(() => {});
    return () => {
      live = false;
    };
  }, [on]);

  if (!on || !data?.summary) return null;
  const s = data.summary;
  return (
    <section className="space-y-1 rounded-lg border p-4" aria-label="Last session">
      <h2 className="text-base font-semibold">Your last session</h2>
      <p className="text-sm">
        {s.correct} of {s.answered} answers right in about {s.minutes} min
        {s.doubts > 0 ? `, and you cleared ${s.doubts} doubt${s.doubts === 1 ? "" : "s"}` : ""}.
      </p>
      {s.strongest ? (
        <p className="text-sm">
          Strongest moment: {s.strongest}, {s.strongest_streak} right in a row.
        </p>
      ) : null}
      {data.next ? (
        <p className="text-sm">
          Next:{" "}
          <Link href={data.next.href} className="underline underline-offset-2">
            {data.next.title}
          </Link>{" "}
          <span className="text-muted-foreground">about {data.next.minutes} min</span>
        </p>
      ) : null}
    </section>
  );
}
