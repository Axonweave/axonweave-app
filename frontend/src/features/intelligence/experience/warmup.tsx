"use client";

import { useEffect, useState } from "react";
import { Button } from "@/components/ui/button";
import { newIdempotencyKey, revisionApi } from "@/lib/api/revision";
import { warmupApi, type Warmup as Cards } from "@/lib/api/intelligence/experience";
import { useFlags } from "../shared/use-flags";

/** Three questions from your recent sessions, the ones most likely to have faded, to start with.
 *  Hidden while the feature is off or when there is nothing from recent days. */
export function Warmup() {
  const { isOn } = useFlags();
  const on = isOn("experience.warmup");
  const [data, setData] = useState<Cards | null>(null);
  const [index, setIndex] = useState(0);
  const [shown, setShown] = useState(false);

  useEffect(() => {
    if (!on) return;
    let live = true;
    warmupApi
      .get()
      .then((d) => {
        if (live) setData(d);
      })
      .catch(() => {});
    return () => {
      live = false;
    };
  }, [on]);

  if (!on || !data || data.cards.length === 0) return null;
  const card = data.cards[index];

  async function rate(ok: boolean) {
    if (!card) return;
    setShown(false);
    setIndex((i) => i + 1);
    await revisionApi
      .review(card.id, { rating: ok ? "good" : "again", idempotency_key: newIdempotencyKey() })
      .catch(() => {});
  }

  return (
    <section className="space-y-2 rounded-lg border p-4" aria-label="Warm-up">
      <h2 className="text-base font-semibold">Warm up from last time</h2>
      {card ? (
        <>
          <p className="text-muted-foreground text-xs">
            Question {index + 1} of {data.cards.length}
          </p>
          <p className="text-sm font-medium">{card.front}</p>
          {shown ? (
            <>
              <p className="text-sm">{card.back}</p>
              <div className="flex gap-2">
                <Button size="sm" onClick={() => void rate(true)}>
                  Got it
                </Button>
                <Button size="sm" variant="outline" onClick={() => void rate(false)}>
                  Not yet
                </Button>
              </div>
            </>
          ) : (
            <Button size="sm" variant="outline" onClick={() => setShown(true)}>
              Show answer
            </Button>
          )}
        </>
      ) : (
        <p className="text-sm">Warmed up. Time for the real work.</p>
      )}
    </section>
  );
}
