"use client";

import { useEffect, useState } from "react";
import { languageApi, type LanguageMix } from "@/lib/api/intelligence/tutor-policy";
import { useFlags } from "../shared/use-flags";

const LABELS: Record<string, string> = {
  english: "English",
  hinglish: "Hindi and English (Hinglish)",
  hindi: "Hindi",
  tamil_english: "Tamil and English",
  malayalam_english: "Malayalam and English",
  spanish: "Spanish",
  french: "French",
};

/** Settings control for the language the tutor explains in; key terms stay in English with a gloss. */
export function LanguageSetting() {
  const { isOn } = useFlags();
  const on = isOn("tutor_policy.language_mix");
  const [state, setState] = useState<LanguageMix | null>(null);

  useEffect(() => {
    if (!on) return;
    let live = true;
    languageApi
      .get()
      .then((s) => {
        if (live) setState(s);
      })
      .catch(() => {});
    return () => {
      live = false;
    };
  }, [on]);

  if (!on || !state) return null;
  return (
    <div className="space-y-2 rounded-lg border p-4">
      <label htmlFor="language-mix" className="text-base font-semibold">
        Tutor language
      </label>
      <p className="text-muted-foreground text-sm">
        The tutor explains in this language. Key terms stay in English with a short gloss.
      </p>
      <select
        id="language-mix"
        className="border-input bg-background rounded-md border px-2 py-1 text-sm"
        value={state.mix}
        onChange={(e) =>
          void languageApi
            .set(e.target.value)
            .then(setState)
            .catch(() => {})
        }
      >
        {state.options.map((o) => (
          <option key={o} value={o}>
            {LABELS[o] ?? o}
          </option>
        ))}
      </select>
    </div>
  );
}
