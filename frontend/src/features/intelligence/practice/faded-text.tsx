"use client";

import { useEffect, useState } from "react";
import { fadingApi, type FadedNote } from "@/lib/api/intelligence/practice";
import { useFlags } from "../shared/use-flags";

/** A note's text with some words hidden as your mastery of it rises. Click the gaps (or the button)
 *  to reveal; nothing is ever locked. Falls back to the plain text while the feature is off. */
export function FadedText({
  subjectId,
  noteId,
  body,
}: {
  subjectId: string;
  noteId: string;
  body: string;
}) {
  const { isOn } = useFlags();
  const on = isOn("practice.fading");
  const [faded, setFaded] = useState<FadedNote | null>(null);
  const [shown, setShown] = useState<Set<number>>(new Set());
  const [all, setAll] = useState(false);

  useEffect(() => {
    if (!on) return;
    let live = true;
    fadingApi
      .fade(subjectId, noteId)
      .then((d) => {
        if (live) setFaded(d);
      })
      .catch(() => {});
    return () => {
      live = false;
    };
  }, [on, subjectId, noteId, body]);

  if (!on || !faded || faded.hidden_words === 0) return <>{body}</>;
  return (
    <>
      {faded.segments.map((s, i) =>
        s.hidden && !all && !shown.has(i) ? (
          <button
            key={i}
            type="button"
            aria-label="Reveal hidden word"
            className="bg-muted text-muted-foreground mx-0.5 rounded px-1"
            onClick={() => setShown((p) => new Set(p).add(i))}
          >
            {"_".repeat(Math.min(Math.max(s.text.length, 3), 10))}
          </button>
        ) : (
          <span key={i}>{s.text}</span>
        ),
      )}{" "}
      {!all ? (
        <button
          type="button"
          className="text-primary text-xs underline underline-offset-2"
          onClick={() => setAll(true)}
        >
          Show all
        </button>
      ) : null}
    </>
  );
}
