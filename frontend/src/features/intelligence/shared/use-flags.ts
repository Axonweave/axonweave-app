"use client";

import { useEffect, useState } from "react";
import { flagsApi } from "@/lib/api/intelligence/flags";

/** One request for the whole page: every screen shares the same answer. */
let pending: Promise<Set<string>> | null = null;

export function loadFlags(): Promise<Set<string>> {
  if (!pending) {
    pending = flagsApi
      .enabled()
      .then((keys) => new Set(keys))
      .catch(() => {
        pending = null; // try again next time; until then every feature stays off
        return new Set<string>();
      });
  }
  return pending;
}

export function resetFlags(): void {
  pending = null;
}

/** Which intelligence features are on for this learner. A screen renders nothing while its flag is
 *  off, and while the answer is still loading. */
export function useFlags(): { isOn: (key: string) => boolean; ready: boolean } {
  const [flags, setFlags] = useState<Set<string> | null>(null);

  useEffect(() => {
    let live = true;
    loadFlags().then((f) => {
      if (live) setFlags(f);
    });
    return () => {
      live = false;
    };
  }, []);

  return { isOn: (key) => flags?.has(key) ?? false, ready: flags !== null };
}
