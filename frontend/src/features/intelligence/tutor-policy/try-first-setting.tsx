"use client";

import { useEffect, useState } from "react";
import {
  tutorPolicyApi,
  type TryFirstMode,
  type TryFirstState,
} from "@/lib/api/intelligence/tutor-policy";
import { useFlags } from "../shared/use-flags";

const OPTIONS: { value: TryFirstMode; label: string; hint: string }[] = [
  { value: "on", label: "On", hint: "The tutor asks you to try before it explains, step by step." },
  { value: "light", label: "Light", hint: "Only an occasional nudge to try first." },
  { value: "off", label: "Off", hint: "The tutor just answers." },
];

/** Settings control for "try first": on, light or off. You can always ask for the answer. */
export function TryFirstSetting() {
  const { isOn } = useFlags();
  const on = isOn("tutor_policy.try_first");
  const [state, setState] = useState<TryFirstState | null>(null);

  useEffect(() => {
    if (!on) return;
    let live = true;
    tutorPolicyApi
      .tryFirst()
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
    <fieldset className="space-y-2 rounded-lg border p-4">
      <legend className="px-1 text-base font-semibold">Try first</legend>
      <p className="text-muted-foreground text-sm">
        Whether the tutor asks for an attempt before explaining. A &ldquo;Show me the answer&rdquo;
        link is always there.
      </p>
      {OPTIONS.map((o) => (
        <label key={o.value} className="flex items-start gap-2 text-sm">
          <input
            type="radio"
            name="try-first"
            checked={state.mode === o.value}
            onChange={() =>
              void tutorPolicyApi
                .setTryFirst(o.value)
                .then(setState)
                .catch(() => {})
            }
          />
          <span>
            <span className="font-medium">{o.label}</span>: {o.hint}
          </span>
        </label>
      ))}
    </fieldset>
  );
}
