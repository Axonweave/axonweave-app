"use client";

import { useEffect, useState } from "react";
import { adaptiveApi, type AdaptivePicks as Picks } from "@/lib/api/intelligence/practice";
import { useFlags } from "../shared/use-flags";

/** The questions of this quiz that tell the most about what you know, from your own ratings. They
 *  are a guide to where to start; the quiz itself is unchanged. Hidden while the feature is off. */
export function AdaptivePicks({ quizId }: { quizId: string }) {
  const { isOn } = useFlags();
  const on = isOn("practice.adaptive_quiz");
  const [data, setData] = useState<Picks | null>(null);

  useEffect(() => {
    if (!on) return;
    let live = true;
    adaptiveApi
      .get(quizId)
      .then((d) => {
        if (live) setData(d);
      })
      .catch(() => {});
    return () => {
      live = false;
    };
  }, [on, quizId]);

  if (!on || !data || data.picks.length === 0) return null;
  return (
    <section className="space-y-1 rounded-lg border p-3" aria-label="Adaptive picks">
      <h2 className="text-base font-semibold">Short on time? Start with these</h2>
      <p className="text-muted-foreground text-xs">
        {data.picks.length} of {data.total} questions that map your knowledge best:
      </p>
      <ul className="flex flex-wrap gap-2 text-sm">
        {data.picks.map((p) => (
          <li key={p.question_id} className="rounded-md border px-2 py-0.5">
            #{p.number} · {p.topic}
          </li>
        ))}
      </ul>
    </section>
  );
}
