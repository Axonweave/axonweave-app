"use client";

import Link from "next/link";
import { useToday } from "./use-today";

/** The best next steps for today, with how long each takes and why. Hidden while the feature is
 *  off or when there is nothing to suggest. */
export function TodayScreen() {
  const today = useToday();
  if (!today || today.actions.length === 0) return null;
  return (
    <section className="space-y-2 rounded-lg border p-4" aria-label="Today">
      <h2 className="text-base font-semibold">Today</h2>
      <ol className="space-y-2">
        {today.actions.map((a) => (
          <li key={a.kind + a.title} className="text-sm">
            <Link href={a.href} className="font-medium underline underline-offset-2">
              {a.title}
            </Link>{" "}
            <span className="text-muted-foreground">about {a.minutes} min</span>
            {a.why ? <span className="text-muted-foreground block text-xs">{a.why}</span> : null}
          </li>
        ))}
      </ol>
    </section>
  );
}
