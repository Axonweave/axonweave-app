"use client";

import { useEffect, useState } from "react";
import { Button } from "@/components/ui/button";
import {
  experimentsApi,
  type TrustExperimentResult,
  type TrustExperiments,
} from "@/lib/api/intelligence/trust";
import { useFlags } from "../shared/use-flags";

const pct = (x: number | null) => (x === null ? "n/a" : `${Math.round(x * 100)}%`);
const points = (x: number | null) => (x === null ? "n/a" : `${Math.round(x * 100)} points`);

function Result({ r }: { r: TrustExperimentResult }) {
  return (
    <div className="space-y-1 text-sm">
      <h3 className="font-medium">
        Your week without {r.label}
        {r.stopped_early ? " (stopped early)" : ""}
      </h3>
      <p>
        Before: {pct(r.baseline_accuracy)} right ({r.baseline_answers} answers). During:{" "}
        {pct(r.trial_accuracy)} right ({r.trial_answers} answers).
      </p>
      {r.difference !== null && r.low !== null && r.high !== null ? (
        <p>
          Difference: {points(r.difference)}, and it could plausibly be anywhere from{" "}
          {points(r.low)} to {points(r.high)}.
        </p>
      ) : null}
      <p className="text-muted-foreground">{r.note}</p>
    </div>
  );
}

/** "Try this week without X": a week with one feature off, then a comparison of your own recall
 *  that states its uncertainty. Needs your agreement; the feature is switched back on after. */
export function PersonalExperiments() {
  const { isOn } = useFlags();
  const on = isOn("trust.personal_experiments");
  const [data, setData] = useState<TrustExperiments | null>(null);
  const [agree, setAgree] = useState(false);
  const [busy, setBusy] = useState(false);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    if (!on) return;
    let live = true;
    experimentsApi
      .get()
      .then((d) => {
        if (live) setData(d);
      })
      .catch(() => {});
    return () => {
      live = false;
    };
  }, [on]);

  if (!on || !data) return null;
  const feature = data.features[0];
  if (!feature && !data.running && !data.result) return null;

  async function run(action: () => Promise<TrustExperiments>) {
    setBusy(true);
    setFailed(false);
    try {
      setData(await action());
      setAgree(false);
    } catch {
      setFailed(true);
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="space-y-3 rounded-lg border p-4" aria-label="Personal experiment">
      <h2 className="text-base font-semibold">Try it without</h2>
      {data.running ? (
        <div className="space-y-2 text-sm">
          <p>
            Day {data.running.day} of {data.running.days} without {data.running.label}. It comes
            back by itself at the end.
          </p>
          <Button
            size="sm"
            variant="outline"
            disabled={busy}
            onClick={() => void run(() => experimentsApi.stop())}
          >
            Stop and switch it back on
          </Button>
        </div>
      ) : feature ? (
        <div className="space-y-2 text-sm">
          <p>
            Try this week without {feature.label}, then see whether your recall changed. The
            comparison uses your own answers and says how unsure it is.
          </p>
          <label className="flex items-start gap-2">
            <input
              type="checkbox"
              checked={agree}
              onChange={(e) => setAgree(e.target.checked)}
              className="mt-1"
            />
            <span>I agree my answers from the week before and this week are compared.</span>
          </label>
          <Button
            size="sm"
            disabled={busy || !agree}
            onClick={() => void run(() => experimentsApi.start(feature.key, true))}
          >
            Try this week without it
          </Button>
        </div>
      ) : null}
      {failed ? <p className="text-destructive text-sm">That did not work. Try again.</p> : null}
      {data.result ? <Result r={data.result} /> : null}
    </section>
  );
}
