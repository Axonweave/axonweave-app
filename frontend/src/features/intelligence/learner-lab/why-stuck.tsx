"use client";

import { useEffect, useState } from "react";
import { Button } from "@/components/ui/button";
import { learnerLabApi, type LearnerLabDiagnosis } from "@/lib/api/intelligence/learner-lab";

/** "Why might I be stuck?": earlier concepts worth checking, from the prerequisite links. Shown
 *  only when the server has Learner Lab switched on; the answer is a list of possibilities. */
export function WhyStuck({ subjectId, nodeId }: { subjectId: string; nodeId: string }) {
  const [available, setAvailable] = useState(false);
  const [result, setResult] = useState<LearnerLabDiagnosis | null>(null);
  const [busy, setBusy] = useState(false);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    let live = true;
    learnerLabApi
      .settings()
      .then((s) => {
        if (live) setAvailable(s.available);
      })
      .catch(() => {});
    return () => {
      live = false;
    };
  }, []);

  if (!available) return null;

  async function run() {
    setBusy(true);
    setFailed(false);
    try {
      setResult(await learnerLabApi.diagnosis(subjectId, nodeId));
    } catch {
      setFailed(true);
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="space-y-2" aria-label="Why might I be stuck">
      <h4 className="text-muted-foreground text-xs font-medium uppercase">Stuck on this?</h4>
      <Button type="button" variant="outline" size="sm" disabled={busy} onClick={() => void run()}>
        {busy ? "Checking…" : "Why might I be stuck?"}
      </Button>
      {failed ? <p className="text-destructive text-sm">Could not check this concept.</p> : null}
      {result ? (
        <div className="space-y-1 text-sm">
          {result.suspects.length === 0 ? (
            <p>No earlier concept stands out, or this concept has no prerequisites linked.</p>
          ) : (
            <ol className="list-decimal space-y-1 pl-5">
              {result.suspects.map((s) => (
                <li key={s.concept_id}>
                  <span className="font-medium">{s.name}</span>
                  <span className="text-muted-foreground block text-xs">
                    {s.path.join(" → ")}. {s.reason}
                  </span>
                </li>
              ))}
            </ol>
          )}
          <p className="text-muted-foreground text-xs">{result.note}</p>
        </div>
      ) : null}
    </section>
  );
}
