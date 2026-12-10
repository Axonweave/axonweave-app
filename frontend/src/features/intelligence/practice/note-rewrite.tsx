"use client";

import { useEffect, useState } from "react";
import { Button } from "@/components/ui/button";
import { rewriteApi, type NoteRewriteState } from "@/lib/api/intelligence/practice";
import { useFlags } from "../shared/use-flags";

const LABEL: Record<string, string> = {
  analogy: "As an analogy",
  example: "As an example",
  simpler: "In simpler words",
  steps: "In steps",
};

/** Under a note you keep forgetting: another way to see it. Your note is never changed; the new
 *  wording sits beside it. Hidden while the feature is off. */
export function NoteRewrite({ noteId }: { noteId: string }) {
  const { isOn } = useFlags();
  const on = isOn("practice.rewrite_forgotten");
  const [state, setState] = useState<NoteRewriteState | null>(null);
  const [busy, setBusy] = useState(false);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    if (!on) return;
    let live = true;
    rewriteApi
      .get(noteId)
      .then((s) => {
        if (live) setState(s);
      })
      .catch(() => {});
    return () => {
      live = false;
    };
  }, [on, noteId]);

  if (!on || !state || (!state.eligible && !state.latest)) return null;

  async function make() {
    setBusy(true);
    setFailed(false);
    try {
      setState(await rewriteApi.make(noteId));
    } catch {
      setFailed(true);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="space-y-1 text-xs">
      {state.latest ? (
        <p>
          <span className="font-medium">{LABEL[state.latest.style] ?? "Another way"}:</span>{" "}
          {state.latest.body}
        </p>
      ) : null}
      {state.eligible ? (
        <Button size="xs" variant="outline" disabled={busy} onClick={() => void make()}>
          {busy ? "Writing…" : "Show this another way"}
        </Button>
      ) : null}
      {failed ? <p className="text-muted-foreground">Not available right now.</p> : null}
    </div>
  );
}
