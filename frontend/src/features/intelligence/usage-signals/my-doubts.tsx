"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { doubtedApi, type MyDoubt } from "@/lib/api/intelligence/usage-signals";
import { useFlags } from "../shared/use-flags";

/** "My doubts": the parts of tutor answers you doubted, newest first. Each opens its conversation.
 *  Hidden while the feature is off or there is nothing to show. */
export function MyDoubts() {
  const { isOn } = useFlags();
  const on = isOn("usage_signals.doubted_passages");
  const [items, setItems] = useState<MyDoubt[]>([]);

  useEffect(() => {
    if (!on) return;
    let live = true;
    doubtedApi
      .mine()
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
    <section className="space-y-2 rounded-lg border p-4" aria-labelledby="my-doubts-title">
      <h2 id="my-doubts-title" className="text-base font-semibold">
        My doubts
      </h2>
      <ul className="divide-y text-sm">
        {items.map((d) => (
          <li key={`${d.message_id}-${d.start}-${d.end}`} className="py-2">
            <Link href={`/ai-tutor/${d.conversation_id}`} className="underline decoration-dotted">
              {d.snippet}
            </Link>
          </li>
        ))}
      </ul>
    </section>
  );
}
