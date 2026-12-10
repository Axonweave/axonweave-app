"use client";

import { useState } from "react";
import { Button } from "@/components/ui/button";
import { newIdempotencyKey, revisionApi } from "@/lib/api/revision";

export interface RunnerCard {
  id: string;
  front: string;
  back: string;
}

/** Shows cards one at a time: question, show answer, then Got it / Not yet (the normal review
 *  endpoint). Calls `onDone` after the last card. */
export function CardRunner({ cards, onDone }: { cards: RunnerCard[]; onDone?: () => void }) {
  const [index, setIndex] = useState(0);
  const [shown, setShown] = useState(false);
  const card = cards[index];

  async function rate(ok: boolean) {
    if (!card) return;
    setShown(false);
    setIndex((i) => i + 1);
    if (index + 1 >= cards.length) onDone?.();
    await revisionApi
      .review(card.id, { rating: ok ? "good" : "again", idempotency_key: newIdempotencyKey() })
      .catch(() => {});
  }

  if (!card) return null;
  return (
    <div className="space-y-2">
      <p className="text-muted-foreground text-xs">
        Card {index + 1} of {cards.length}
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
    </div>
  );
}
