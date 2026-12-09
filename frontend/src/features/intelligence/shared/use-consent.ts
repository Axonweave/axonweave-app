"use client";

import { useCallback, useEffect, useState } from "react";
import { learnerLabApi, type LearnerLabSettings } from "@/lib/api/intelligence/learner-lab";
import { resetGate } from "./event-sender";

/** The learner's "learn from how I study" choice. `settings` is null until loaded or when the
 *  server has the feature off. */
export function useConsent(): {
  settings: LearnerLabSettings | null;
  setTracking: (on: boolean) => Promise<void>;
} {
  const [settings, setSettings] = useState<LearnerLabSettings | null>(null);

  useEffect(() => {
    let live = true;
    learnerLabApi
      .settings()
      .then((s) => {
        if (live) setSettings(s);
      })
      .catch(() => {});
    return () => {
      live = false;
    };
  }, []);

  const setTracking = useCallback(async (on: boolean) => {
    setSettings(await learnerLabApi.setTracking(on));
    resetGate();
  }, []);

  return { settings, setTracking };
}
