"use client";

import { useEffect, useState } from "react";
import { Button } from "@/components/ui/button";
import { returnApi, type GentleReturn as Restart } from "@/lib/api/intelligence/experience";
import { CardRunner } from "../shared/card-runner";
import { useFlags } from "../shared/use-flags";

/** After a few days away: a short, easy restart with the cards worth saving first, and a calm pace
 *  for the rest, instead of a wall of overdue cards. Hidden unless it applies. */
export function GentleReturn() {
  const { isOn } = useFlags();
  const on = isOn("experience.gentle_return");
  const [data, setData] = useState<Restart | null>(null);
  const [started, setStarted] = useState(false);
  const [done, setDone] = useState(false);

  useEffect(() => {
    if (!on) return;
    let live = true;
    returnApi
      .get()
      .then((d) => {
        if (live) setData(d);
      })
      .catch(() => {});
    return () => {
      live = false;
    };
  }, [on]);

  if (!on || !data || !data.applies || data.cards.length === 0) return null;
  return (
    <section className="space-y-2 rounded-lg border p-4" aria-label="Welcome back">
      <h2 className="text-base font-semibold">Welcome back</h2>
      {done ? (
        <p className="text-sm">
          That is a good restart. The rest can wait: about {data.per_day} a day is plenty.
        </p>
      ) : started ? (
        <CardRunner cards={data.cards} onDone={() => setDone(true)} />
      ) : (
        <>
          <p className="text-sm">
            Here are the {data.cards.length} cards worth saving first. The other {data.remaining}{" "}
            can be spread over the next days, about {data.per_day} a day.
          </p>
          <Button size="sm" onClick={() => setStarted(true)}>
            Start with these {data.cards.length}
          </Button>
        </>
      )}
    </section>
  );
}
