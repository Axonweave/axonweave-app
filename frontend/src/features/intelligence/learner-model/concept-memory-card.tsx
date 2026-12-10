"use client";

import { useEffect, useState } from "react";
import { conceptMemoryApi, type ConceptMemory } from "@/lib/api/intelligence/learner-model";
import { useFlags } from "../shared/use-flags";

const SHOWN = 5; // weakest concepts listed

/** The concepts you are most likely to have forgotten, from your flashcard schedule. */
export function ConceptMemoryCard() {
  const { isOn } = useFlags();
  const on = isOn("learner_model.concept_forgetting");
  const [items, setItems] = useState<ConceptMemory[]>([]);

  useEffect(() => {
    if (!on) return;
    let live = true;
    conceptMemoryApi
      .list()
      .then((d) => {
        if (live) setItems(d.slice(0, SHOWN));
      })
      .catch(() => {});
    return () => {
      live = false;
    };
  }, [on]);

  if (!on || items.length === 0) return null;
  return (
    <section className="space-y-1 rounded-lg border p-4" aria-labelledby="concept-memory-title">
      <h2 id="concept-memory-title" className="text-base font-semibold">
        Most likely to be forgotten
      </h2>
      <ul className="text-sm">
        {items.map((m) => (
          <li key={m.concept_id}>
            {m.name}: about {Math.round(m.recall * 100)}% recall today ({m.cards}{" "}
            {m.cards === 1 ? "card" : "cards"})
          </li>
        ))}
      </ul>
    </section>
  );
}
