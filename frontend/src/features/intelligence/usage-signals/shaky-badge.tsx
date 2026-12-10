"use client";

import { useEffect, useState } from "react";
import { responseTimeApi } from "@/lib/api/intelligence/usage-signals";
import { useFlags } from "../shared/use-flags";

/** A small note on a concept the learner answers correctly but slowly. Renders nothing when the
 *  feature is off, there is not enough evidence, or the concept is not shaky. */
export function ShakyBadge({ conceptId }: { conceptId: string }) {
  const { isOn } = useFlags();
  const on = isOn("usage_signals.response_time");
  const [shaky, setShaky] = useState<{ slow: number; correct: number } | null>(null);

  useEffect(() => {
    if (!on) return;
    let live = true;
    responseTimeApi
      .shaky()
      .then((d) => {
        const hit = d.concepts.find((c) => c.concept_id === conceptId && c.shaky);
        if (live) setShaky(hit ? { slow: hit.slow_correct, correct: hit.correct } : null);
      })
      .catch(() => {});
    return () => {
      live = false;
    };
  }, [on, conceptId]);

  if (!on || !shaky) return null;
  return (
    <p className="text-muted-foreground text-xs" role="note">
      Shaky: {shaky.slow} of your {shaky.correct} right answers here took much longer than usual.
    </p>
  );
}
