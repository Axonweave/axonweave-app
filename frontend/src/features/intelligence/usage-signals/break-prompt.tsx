"use client";

import { useEffect, useState } from "react";
import { Button } from "@/components/ui/button";
import { useAttention } from "./use-attention";

/** A light, dismissible "time for a short break" once the learner has been in the app for about
 *  as long as they usually stay focused. Renders nothing while the feature is off. */
export function BreakPrompt() {
  const advice = useAttention();
  const [show, setShow] = useState(false);
  const after = advice?.break_after_minutes;

  useEffect(() => {
    if (!after) return;
    const timer = setTimeout(() => setShow(true), after * 60_000);
    return () => clearTimeout(timer);
  }, [after]);

  if (!advice || !show) return null;
  return (
    <div
      role="status"
      className="bg-background fixed bottom-4 left-4 z-40 max-w-xs space-y-2 rounded-lg border p-4 shadow"
    >
      <p className="text-sm">You have been going for about {after} minutes. A short break helps.</p>
      <Button size="sm" variant="ghost" onClick={() => setShow(false)}>
        Keep going
      </Button>
    </div>
  );
}
