"use client";

import { useEffect, useState } from "react";
import { Button } from "@/components/ui/button";
import {
  doubtCardApi,
  doubtCheckApi,
  type CardSet,
  type DoubtCheck,
  type DoubtCheckResult,
} from "@/lib/api/intelligence/tutor-policy";
import { useFlags } from "../shared/use-flags";

/** Extra actions at the end of the doubt popup: a one-question check of your understanding.
 *  Hidden while the feature is off. */
export function DoubtActions({
  messageId,
  text,
  explanation,
  disabled,
}: {
  messageId: string;
  text: string;
  explanation: string;
  disabled: boolean;
}) {
  const { isOn } = useFlags();
  const [check, setCheck] = useState<DoubtCheck | null>(null);
  const [result, setResult] = useState<DoubtCheckResult | null>(null);
  const [picked, setPicked] = useState<number | null>(null);
  const [state, setState] = useState<"idle" | "busy" | "none">("idle");
  const cardOn = isOn("tutor_policy.doubt_to_card");
  const [sets, setSets] = useState<CardSet[]>([]);
  const [setId, setSetId] = useState("");
  const [cardMsg, setCardMsg] = useState<string | null>(null);

  useEffect(() => {
    if (!cardOn) return;
    let live = true;
    doubtCardApi
      .sets()
      .then((r) => {
        if (!live) return;
        setSets(r);
        setSetId((cur) => cur || r[0]?.id || "");
      })
      .catch(() => {});
    return () => {
      live = false;
    };
  }, [cardOn]);

  if (!isOn("tutor_policy.doubt_followup") && !cardOn) return null;

  async function makeCard() {
    setCardMsg(null);
    try {
      await doubtCardApi.make({ messageId, setId, passage: text, explanation });
      setCardMsg("Card added to your set.");
    } catch {
      setCardMsg("Could not add the card (it may already exist, or the set is full).");
    }
  }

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
      {cardOn ? (
        <div className="flex flex-wrap items-center gap-2">
          {sets.length > 0 ? (
            <>
              <label htmlFor="doubt-card-set" className="sr-only">
                Flashcard set
              </label>
              <select
                id="doubt-card-set"
                className="border-input bg-background max-w-48 rounded-md border px-2 py-1 text-sm"
                value={setId}
                onChange={(e) => setSetId(e.target.value)}
              >
                {sets.map((x) => (
                  <option key={x.id} value={x.id}>
                    {x.title}
                  </option>
                ))}
              </select>
              <Button
                type="button"
                size="sm"
                variant="outline"
                disabled={disabled || !setId}
                onClick={() => void makeCard()}
              >
                Make a card
              </Button>
            </>
          ) : (
            <p className="text-muted-foreground text-xs">
              Make a flashcard set first to save cards from doubts.
            </p>
          )}
          {cardMsg ? (
            <p role="status" className="text-xs">
              {cardMsg}
            </p>
          ) : null}
        </div>
      ) : null}
      {!isOn("tutor_policy.doubt_followup") ? null : !check ? (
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
