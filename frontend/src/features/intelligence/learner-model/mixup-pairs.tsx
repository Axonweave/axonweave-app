"use client";

import { useEffect, useState } from "react";
import { interferenceApi, type ConfusablePair } from "@/lib/api/intelligence/learner-model";
import { useFlags } from "../shared/use-flags";

/** "You often mix these up": pairs of similar concepts you keep getting wrong together. Shown only
 *  with enough evidence, and hidden while the feature is off. */
export function MixUpPairs({ subjectId }: { subjectId: string }) {
  const { isOn } = useFlags();
  const on = isOn("learner_model.interference");
  const [pairs, setPairs] = useState<ConfusablePair[]>([]);

  useEffect(() => {
    if (!on) return;
    let live = true;
    interferenceApi
      .pairs(subjectId)
      .then((d) => {
        if (live) setPairs(d);
      })
      .catch(() => {});
    return () => {
      live = false;
    };
  }, [on, subjectId]);

  if (!on || pairs.length === 0) return null;
  return (
    <section className="space-y-1 rounded-lg border p-4" aria-labelledby="mixup-title">
      <h2 id="mixup-title" className="text-base font-semibold">
        You often mix these up
      </h2>
      <ul className="text-sm">
        {pairs.map((p) => (
          <li key={`${p.a_id}-${p.b_id}`}>
            {p.a_name} and {p.b_name}: you got both wrong close together {p.together} times.
          </li>
        ))}
      </ul>
    </section>
  );
}
