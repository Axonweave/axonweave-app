"use client";

import { Button } from "@/components/ui/button";
import type { Confidence } from "@/lib/api/revision-studio";
import { useFlags } from "../shared/use-flags";

const LEVELS: { value: Confidence; label: string }[] = [
  { value: "sure", label: "Sure" },
  { value: "unsure", label: "Unsure" },
  { value: "guess", label: "Guess" },
];

/** An optional "how sure are you?" tap before an answer is shown. Skippable: the caller always
 *  keeps its own reveal button. Renders nothing while the feature is off. */
export function ConfidenceTap({
  value,
  onChange,
}: {
  value: Confidence | null;
  onChange: (value: Confidence | null) => void;
}) {
  const { isOn } = useFlags();
  if (!isOn("learner_model.calibration")) return null;
  return (
    <div role="group" aria-label="How sure are you?" className="flex items-center gap-2">
      <span className="text-muted-foreground text-xs">How sure are you? (optional)</span>
      {LEVELS.map((l) => (
        <Button
          key={l.value}
          type="button"
          size="sm"
          variant={value === l.value ? "default" : "outline"}
          aria-pressed={value === l.value}
          onClick={() => onChange(value === l.value ? null : l.value)}
        >
          {l.label}
        </Button>
      ))}
    </div>
  );
}
