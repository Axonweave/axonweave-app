"use client";

import { useEffect } from "react";
import { track } from "./event-sender";

/** Marks that the learner opened a study format ("quiz", "flashcards" or "reread"). Only a fixed
 *  word is sent, and only when tracking is on; it never breaks the screen. */
export function useStudyMode(mode: "quiz" | "flashcards" | "reread" | null): void {
  useEffect(() => {
    if (mode) track({ kind: "study_mode", source: "app", hints_used: 0, meta: { mode } });
  }, [mode]);
}
