"use client";

import { useEffect, useRef } from "react";

const MIN_GAP_MS = 5000;

/**
 * Runs `refetch` when the learner comes back to this tab or window. A quiz, flashcard or recall
 * result recorded elsewhere then shows up in the studio's colours without a manual refresh.
 */
export function useRefetchOnFocus(refetch: () => void) {
  const latest = useRef(refetch);
  useEffect(() => {
    latest.current = refetch;
  });
  useEffect(() => {
    let last = Date.now();
    const run = () => {
      if (document.visibilityState === "hidden" || Date.now() - last < MIN_GAP_MS) return;
      last = Date.now();
      latest.current();
    };
    window.addEventListener("focus", run);
    document.addEventListener("visibilitychange", run);
    return () => {
      window.removeEventListener("focus", run);
      document.removeEventListener("visibilitychange", run);
    };
  }, []);
}
