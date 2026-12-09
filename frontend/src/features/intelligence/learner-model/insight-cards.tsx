"use client";

import { useEffect, useState } from "react";
import { Button } from "@/components/ui/button";
import { insightApi, type InsightCard } from "@/lib/api/intelligence/learner-model";
import { useFlags } from "../shared/use-flags";

/** Up to three notes about your own study patterns, each with the evidence behind it. Each can be
 *  dismissed for good. Hidden while the feature is off or there is nothing to say yet. */
export function InsightCards() {
  const { isOn } = useFlags();
  const on = isOn("learner_model.insight_cards");
  const [cards, setCards] = useState<InsightCard[]>([]);

  useEffect(() => {
    if (!on) return;
    let live = true;
    insightApi
      .list()
      .then((d) => {
        if (live) setCards(d);
      })
      .catch(() => {});
    return () => {
      live = false;
    };
  }, [on]);

  if (!on || cards.length === 0) return null;

  function dismiss(key: string) {
    setCards((c) => c.filter((x) => x.key !== key));
    insightApi.dismiss(key).catch(() => {});
  }

  return (
    <section aria-label="About your study" className="grid gap-3 md:grid-cols-3">
      {cards.map((c) => (
        <article key={c.key} className="space-y-1 rounded-lg border p-4">
          <p className="text-sm font-medium">{c.text}</p>
          <p className="text-muted-foreground text-xs">{c.evidence}</p>
          {c.why ? <p className="text-muted-foreground text-xs">{c.why}</p> : null}
          <Button type="button" size="sm" variant="ghost" onClick={() => dismiss(c.key)}>
            Dismiss
          </Button>
        </article>
      ))}
    </section>
  );
}
