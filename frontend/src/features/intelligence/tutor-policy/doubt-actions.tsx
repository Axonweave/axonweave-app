"use client";

import { useState } from "react";
import { Button } from "@/components/ui/button";
import {
  doubtCheckApi,
  type DoubtCheck,
  type DoubtCheckResult,
} from "@/lib/api/intelligence/tutor-policy";
import { useFlags } from "../shared/use-flags";

/** Extra actions at the end of the doubt popup: a one-question check of your understanding.
 *  Hidden while the feature is off. */
export function DoubtActions({
  messageId,
  text,
  disabled,
}: {
  messageId: string;
  text: string;
  disabled: boolean;
}) {
  const { isOn } = useFlags();
  const [check, setCheck] = useState<DoubtCheck | null>(null);
  const [result, setResult] = useState<DoubtCheckResult | null>(null);
  const [picked, setPicked] = useState<number | null>(null);
  const [state, setState] = useState<"idle" | "busy" | "none">("idle");

  if (!isOn("tutor_policy.doubt_followup")) return null;

  async function start() {
    setState("busy");
    setResult(null);
    setPicked(null);
    try {
      setCheck(await doubtCheckApi.start(messageId, text));
      setState("idle");
    } catch {
      setCheck(null);
      setState("none");
    }
  }

  async function choose(i: number) {
    if (!check || result) return;
    setPicked(i);
    try {
      setResult(await doubtCheckApi.answer(check.id, i));
    } catch {
      setState("none");
    }
  }

  return (
    <div className="space-y-2">
      {!check ? (
        <Button
          type="button"
          size="sm"
          variant="outline"
          disabled={disabled || state === "busy"}
          onClick={() => void start()}
        >
          {state === "busy" ? "Writing a question…" : "Check my understanding"}
        </Button>
      ) : (
        <div className="border-border space-y-2 rounded-md border p-3">
          <p className="font-medium">{check.question}</p>
          <ul className="space-y-1">
            {check.options.map((o, i) => (
              <li key={o}>
                <Button
                  type="button"
                  size="sm"
                  variant={picked === i ? "default" : "outline"}
                  className="h-auto w-full justify-start py-1.5 text-left whitespace-normal"
                  disabled={result !== null}
                  onClick={() => void choose(i)}
                >
                  {o}
                </Button>
              </li>
            ))}
          </ul>
          {result ? (
            <p role="status" className="text-sm">
              {result.correct
                ? "Yes, that is right."
                : `Not quite. The answer is: ${check.options[result.correct_index]}`}
            </p>
          ) : null}
        </div>
      )}
      {state === "none" ? (
        <p className="text-muted-foreground text-xs">
          A check question is not available right now.
        </p>
      ) : null}
    </div>
  );
}
