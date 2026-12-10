"use client";

import { useEffect, useState } from "react";
import { thinkingRatioApi, type ThinkingRatio } from "@/lib/api/intelligence/practice";
import { useFlags } from "../shared/use-flags";

const LABELS: Record<string, string> = {
  mostly_ai: "Mostly the AI writing",
  mixed: "Mixed",
  mostly_you: "Mostly you writing",
};

/** A small meter: how much of this conversation you wrote versus the AI. Counts only, and it
 *  describes who did the work rather than grading it. Hidden while the feature is off or there is
 *  too little text yet. `refreshKey` changes when new messages arrive. */
export function ThinkingMeter({
  conversationId,
  refreshKey,
}: {
  conversationId: string | null;
  refreshKey: string | number;
}) {
  const { isOn } = useFlags();
  const on = isOn("practice.thinking_ratio");
  const [data, setData] = useState<ThinkingRatio | null>(null);

  useEffect(() => {
    if (!on || !conversationId) return;
    let live = true;
    thinkingRatioApi
      .get(conversationId)
      .then((d) => {
        if (live) setData(d);
      })
      .catch(() => {});
    return () => {
      live = false;
    };
  }, [on, conversationId, refreshKey]);

  if (!on || !conversationId || !data || data.ratio === null) return null;
  const pct = Math.round(data.ratio * 100);
  return (
    <div
      className="text-muted-foreground flex items-center gap-2 text-xs"
      role="img"
      aria-label={`${LABELS[data.band] ?? ""}: you wrote ${pct}% of this conversation`}
    >
      <span className="bg-muted relative block h-1.5 w-16 overflow-hidden rounded-full">
        <span className="bg-primary absolute inset-y-0 left-0" style={{ width: `${pct}%` }} />
      </span>
      <span>You {pct}%</span>
    </div>
  );
}
