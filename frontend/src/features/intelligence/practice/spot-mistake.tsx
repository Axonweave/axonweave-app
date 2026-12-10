"use client";

import { useState } from "react";
import { Button } from "@/components/ui/button";
import { spotApi, type FlawExercise, type FlawResult } from "@/lib/api/intelligence/practice";
import { useFlags } from "../shared/use-flags";

/** "Spot the mistake": a short explanation of this concept with one wrong sentence. Tap the one
 *  you think is wrong. Hidden while the feature is off. */
export function SpotMistake({ conceptId }: { conceptId: string }) {
  const { isOn } = useFlags();
  const [ex, setEx] = useState<FlawExercise | null>(null);
  const [picked, setPicked] = useState<number | null>(null);
  const [result, setResult] = useState<FlawResult | null>(null);
  const [state, setState] = useState<"idle" | "busy" | "none">("idle");

  if (!isOn("practice.spot_mistake")) return null;

  async function start() {
    setState("busy");
    setPicked(null);
    setResult(null);
    try {
      setEx(await spotApi.start(conceptId));
      setState("idle");
    } catch {
      setEx(null);
      setState("none");
    }
  }

  async function choose(i: number) {
    if (!ex || result) return;
    setPicked(i);
    try {
      setResult(await spotApi.answer(ex.id, i));
    } catch {
      setState("none");
    }
  }

  if (!ex) {
    return (
      <div className="space-y-1">
        <Button
          type="button"
          size="sm"
          variant="outline"
          disabled={state === "busy"}
          onClick={() => void start()}
        >
          {state === "busy" ? "Writing…" : "Spot the mistake"}
        </Button>
        {state === "none" ? (
          <p className="text-muted-foreground text-xs">Not available for this concept right now.</p>
        ) : null}
      </div>
    );
  }
  return (
    <section
      className="border-border space-y-2 rounded-md border p-3"
      aria-label="Spot the mistake"
    >
      <p className="text-sm font-medium">One sentence here is wrong. Which one?</p>
      <ol className="space-y-1">
        {ex.sentences.map((s, i) => (
          <li key={s}>
            <Button
              type="button"
              size="sm"
              variant={picked === i ? "default" : "outline"}
              className="h-auto w-full justify-start py-1.5 text-left whitespace-normal"
              disabled={result !== null}
              onClick={() => void choose(i)}
            >
              {s}
            </Button>
          </li>
        ))}
      </ol>
      {result ? (
        <div role="status" className="space-y-1 text-sm">
          <p className="font-medium">{result.correct ? "Yes, you found it." : "Not that one."}</p>
          <p>
            The mistake was sentence {result.flaw_index + 1}. Corrected: {result.correction}
          </p>
          <Button type="button" size="sm" variant="outline" onClick={() => void start()}>
            Another one
          </Button>
        </div>
      ) : null}
    </section>
  );
}
