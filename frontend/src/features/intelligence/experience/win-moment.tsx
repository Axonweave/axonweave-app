"use client";

import { useEffect, useState } from "react";
import { winApi } from "@/lib/api/intelligence/experience";
import { useFlags } from "../shared/use-flags";

const SHOW_MS = 9000;

/** A quiet message when something real happens: a topic first becomes strong, or a hard one comes
 *  right. Never about time spent, at most once a day, and it fades by itself. Hidden while off. */
export function WinMoment() {
  const { isOn } = useFlags();
  const on = isOn("experience.win_moments");
  const [text, setText] = useState<string | null>(null);

  useEffect(() => {
    if (!on) return;
    let live = true;
    winApi
      .check()
      .then((w) => {
        if (live && w.message) setText(w.message);
      })
      .catch(() => {});
    return () => {
      live = false;
    };
  }, [on]);

  useEffect(() => {
    if (!text) return;
    const t = setTimeout(() => setText(null), SHOW_MS);
    return () => clearTimeout(t);
  }, [text]);

  if (!on || !text) return null;
  return (
    <p
      role="status"
      className="bg-background fixed bottom-4 left-4 z-40 max-w-xs rounded-lg border px-4 py-3 text-sm shadow-lg"
    >
      {text}
    </p>
  );
}
