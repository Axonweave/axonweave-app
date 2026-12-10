"use client";

import { useEffect, useState } from "react";
import { hiddenStrengthApi, type HiddenStrength } from "@/lib/api/intelligence/learner-model";
import { useFlags } from "../shared/use-flags";

/** "You know more than you think": concepts you feel unsure about but usually get right. */
export function HiddenStrengths() {
  const { isOn } = useFlags();
  const on = isOn("learner_model.hidden_strength");
  const [items, setItems] = useState<HiddenStrength[]>([]);

  useEffect(() => {
    if (!on) return;
    let live = true;
    hiddenStrengthApi
      .list()
      .then((d) => {
        if (live) setItems(d);
      })
      .catch(() => {});
    return () => {
      live = false;
    };
  }, [on]);

  if (!on || items.length === 0) return null;
  return (
    <section className="space-y-1 rounded-lg border p-4" aria-labelledby="hidden-strengths-title">
      <h2 id="hidden-strengths-title" className="text-base font-semibold">
        You know more than you think
      </h2>
      <ul className="text-sm">
        {items.map((s) => (
          <li key={s.concept_id}>
            {s.name}: you felt unsure {s.answers} times and were right {s.correct} of them.
          </li>
        ))}
      </ul>
    </section>
  );
}
