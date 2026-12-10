"use client";

import { useEffect, useState } from "react";
import { Button } from "@/components/ui/button";
import { newIdempotencyKey, revisionApi } from "@/lib/api/revision";
import { feedApi, type RecallFeed as Feed } from "@/lib/api/intelligence/practice";
import { useFlags } from "../shared/use-flags";

/** A short feed of your own cards, the ones you are most likely to have forgotten first. It has a
 *  clear end: when the cards are done, so is the feed. Hidden while the feature is off. */
export function RecallFeed() {
  const { isOn } = useFlags();
  const on = isOn("practice.recall_feed");
  const [feed, setFeed] = useState<Feed | null>(null);
  const [index, setIndex] = useState(0);
  const [shown, setShown] = useState(false);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (!on) return;
    let live = true;
    feedApi
      .get()
      .then((f) => {
        if (live) setFeed(f);
      })
      .catch(() => {});
    return () => {
      live = false;
    };
  }, [on]);

  if (!on || !feed || feed.cards.length === 0) return null;
  const card = feed.cards[index];

  async function rate(rating: "again" | "good") {
    if (!card) return;
    setBusy(true);
    try {
      await revisionApi.review(card.id, { rating, idempotency_key: newIdempotencyKey() });
    } catch {
      /* the card stays due; moving on is still fine */
    } finally {
      setBusy(false);
      setShown(false);
      setIndex((i) => i + 1);
    }
  }

  return (
    <section className="space-y-2 rounded-lg border p-4" aria-label="Quick recall">
      <h2 className="text-base font-semibold">Quick recall</h2>
      {card ? (
        <>
          <p className="text-muted-foreground text-xs">
            Card {index + 1} of {feed.cards.length}
            {feed.total_due > feed.cards.length
              ? ` (${feed.total_due - feed.cards.length} more are due, for another time)`
              : ""}
          </p>
          <p className="text-sm font-medium">{card.front}</p>
          {shown ? (
            <>
              <p className="text-sm">{card.back}</p>
              <div className="flex gap-2">
                <Button size="sm" disabled={busy} onClick={() => void rate("good")}>
                  Got it
                </Button>
                <Button
                  size="sm"
                  variant="outline"
                  disabled={busy}
                  onClick={() => void rate("again")}
                >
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
        <p className="text-sm">That is all for now. Nice work.</p>
      )}
    </section>
  );
}
