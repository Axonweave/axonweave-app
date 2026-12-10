"use client";

import { useEffect, useState } from "react";
import { formatApi, type StudyFormat } from "@/lib/api/intelligence/practice";
import { useFlags } from "../shared/use-flags";

const LABEL: Record<string, string> = {
  quiz: "a quiz",
  flashcards: "flashcards",
  reread: "rereading your notes",
};

/** A suggested way to study today, with the evidence behind it. Hidden while the feature is off. */
export function FormatSuggestion() {
  const { isOn } = useFlags();
  const on = isOn("practice.format_bandit");
  const [data, setData] = useState<StudyFormat | null>(null);

  useEffect(() => {
    if (!on) return;
    let live = true;
    formatApi
      .get()
      .then((d) => {
        if (live) setData(d);
      })
      .catch(() => {});
    return () => {
      live = false;
    };
  }, [on]);

  if (!on || !data) return null;
  return (
    <section className="rounded-lg border p-4" aria-label="Study format">
      <p className="text-sm font-medium">Try {LABEL[data.format] ?? data.format} today.</p>
      <p className="text-muted-foreground text-xs">
        {data.basis === "history"
          ? "Chosen from how your recall went after each way of studying."
          : "A good default for now. Once you have studied each way a few times it will learn what suits you."}
      </p>
    </section>
  );
}
