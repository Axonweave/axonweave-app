"use client";

import { useState } from "react";
import { Button } from "@/components/ui/button";
import { teachBackApi, type TeachBackResult } from "@/lib/api/intelligence/tutor-policy";
import { useFlags } from "../shared/use-flags";

/** "Explain it back": write what you know about a concept and see which key ideas are missing.
 *  Your text is graded and then dropped; only the score is kept. Hidden while the feature is off. */
export function TeachBack({ conceptId }: { conceptId: string }) {
  const { isOn } = useFlags();
  const [open, setOpen] = useState(false);
  const [text, setText] = useState("");
  const [busy, setBusy] = useState(false);
  const [result, setResult] = useState<TeachBackResult | null>(null);
  const [failed, setFailed] = useState(false);

  if (!isOn("tutor_policy.teach_back")) return null;

  async function submit() {
    setBusy(true);
    setFailed(false);
    try {
      setResult(await teachBackApi.grade(conceptId, text));
    } catch {
      setResult(null);
      setFailed(true);
    } finally {
      setBusy(false);
    }
  }

  if (!open) {
    return (
      <Button type="button" size="sm" variant="outline" onClick={() => setOpen(true)}>
        Explain it back
      </Button>
    );
  }
  return (
    <section className="border-border space-y-2 rounded-md border p-3" aria-label="Explain it back">
      <label htmlFor="teach-back-text" className="text-sm font-medium">
        Explain this concept in your own words
      </label>
      <textarea
        id="teach-back-text"
        rows={4}
        maxLength={2000}
        value={text}
        onChange={(e) => setText(e.target.value)}
        className="border-input bg-background w-full rounded-md border p-2 text-sm"
      />
      <div className="flex gap-2">
        <Button
          type="button"
          size="sm"
          disabled={busy || !text.trim()}
          onClick={() => void submit()}
        >
          {busy ? "Checking…" : "Check my explanation"}
        </Button>
        <Button type="button" size="sm" variant="outline" onClick={() => setOpen(false)}>
          Close
        </Button>
      </div>
      {failed ? (
        <p role="alert" className="text-destructive text-sm">
          Could not check that. This concept may not have a source yet, or the AI is unavailable.
        </p>
      ) : null}
      {result ? (
        <div role="status" className="space-y-1 text-sm">
          <p className="font-medium">
            You covered {Math.round(result.score * 100)}% of the key ideas.
          </p>
          {result.missing.length > 0 ? (
            <>
              <p className="text-muted-foreground text-xs">Still missing:</p>
              <ul className="list-disc pl-5">
                {result.missing.map((m) => (
                  <li key={m.id}>{m.point}</li>
                ))}
              </ul>
            </>
          ) : (
            <p>Nothing missing. Nicely done.</p>
          )}
        </div>
      ) : null}
    </section>
  );
}
