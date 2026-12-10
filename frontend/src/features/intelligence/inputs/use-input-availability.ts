"use client";

import { useEffect, useState } from "react";
import { inputsApi, type InputAvailability, type InputKind } from "@/lib/api/intelligence/inputs";

/** Whether an input kind can be used with the AI provider in use. Null while loading or while the
 *  feature is switched off. */
export function useInputAvailability(kind: InputKind, on: boolean): InputAvailability | null {
  const [state, setState] = useState<InputAvailability | null>(null);
  useEffect(() => {
    if (!on) return;
    let live = true;
    inputsApi
      .availability(kind)
      .then((a) => {
        if (live) setState(a);
      })
      .catch(() => {});
    return () => {
      live = false;
    };
  }, [kind, on]);
  return on ? state : null;
}
