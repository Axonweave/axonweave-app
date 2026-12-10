"use client";

import { useEffect, useState } from "react";
import { attentionApi, type AttentionAdvice } from "@/lib/api/intelligence/usage-signals";
import { useFlags } from "../shared/use-flags";

/** How long a piece of study suits this learner. Null while the feature is off or loading. */
export function useAttention(): AttentionAdvice | null {
  const { isOn } = useFlags();
  const on = isOn("usage_signals.attention_chunking");
  const [advice, setAdvice] = useState<AttentionAdvice | null>(null);

  useEffect(() => {
    if (!on) return;
    let live = true;
    attentionApi
      .advice()
      .then((a) => {
        if (live) setAdvice(a);
      })
      .catch(() => {});
    return () => {
      live = false;
    };
  }, [on]);

  return on ? advice : null;
}
