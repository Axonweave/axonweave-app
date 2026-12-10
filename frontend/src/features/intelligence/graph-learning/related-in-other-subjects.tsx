"use client";

import { useEffect, useState } from "react";
import { relatedApi, type RelatedConcepts } from "@/lib/api/intelligence/graph-learning";
import { useFlags } from "../shared/use-flags";

/** "Related in other subjects": concepts from your other subjects that read like this one, each
 *  with its own source quote. Suggestions only; nothing is linked. Hidden while off or empty. */
export function RelatedInOtherSubjects({ conceptId }: { conceptId: string }) {
  const { isOn } = useFlags();
  const on = isOn("graph_learning.cross_subject");
  const [data, setData] = useState<RelatedConcepts | null>(null);

  useEffect(() => {
    if (!on) return;
    let live = true;
    relatedApi
      .get(conceptId)
      .then((d) => {
        if (live) setData(d);
      })
      .catch(() => {});
    return () => {
      live = false;
    };
  }, [on, conceptId]);

  if (!on || !data || data.concept_id !== conceptId || data.suggestions.length === 0) return null;
  return (
    <section className="space-y-2 rounded-lg border p-3" aria-label="Related in other subjects">
      <h4 className="text-sm font-semibold">Related in other subjects</h4>
      <ul className="space-y-2">
        {data.suggestions.map((s) => (
          <li key={s.concept_id} className="space-y-0.5 text-sm">
            <div>
              <span className="font-medium">{s.name}</span>{" "}
              <span className="text-muted-foreground">in {s.subject_name}</span>
            </div>
            <blockquote className="text-muted-foreground border-l-2 pl-2 text-xs">
              {s.quote}
            </blockquote>
          </li>
        ))}
      </ul>
      <p className="text-muted-foreground text-xs">Suggestions based on your own documents.</p>
    </section>
  );
}
