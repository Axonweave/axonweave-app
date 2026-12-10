"use client";

import { useEffect, useState } from "react";
import { Button } from "@/components/ui/button";
import { misconceptionApi, type MisconceptionCluster } from "@/lib/api/intelligence/learner-model";
import { useFlags } from "../shared/use-flags";

/** Groups of concepts you mix up. A group with no name yet can be named on request; the name and
 *  example are written by the AI from the concept names only. Hidden while the feature is off. */
export function Misconceptions({ subjectId }: { subjectId: string }) {
  const { isOn } = useFlags();
  const on = isOn("learner_model.misconceptions");
  const [groups, setGroups] = useState<MisconceptionCluster[]>([]);
  const [busy, setBusy] = useState(false);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    if (!on) return;
    let live = true;
    misconceptionApi
      .list(subjectId)
      .then((d) => {
        if (live) setGroups(d);
      })
      .catch(() => {});
    return () => {
      live = false;
    };
  }, [on, subjectId]);

  if (!on || groups.length === 0) return null;
  const unnamed = groups.some((g) => !g.label);

  async function name() {
    setBusy(true);
    setFailed(false);
    try {
      setGroups(await misconceptionApi.refresh(subjectId));
    } catch {
      setFailed(true);
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="space-y-2 rounded-lg border p-4" aria-labelledby="misconceptions-title">
      <h2 id="misconceptions-title" className="text-base font-semibold">
        Ideas you often mix up
      </h2>
      <ul className="space-y-2 text-sm">
        {groups.map((g) => (
          <li key={g.key}>
            <p className="font-medium">{g.label ?? g.concepts.map((c) => c.name).join(" · ")}</p>
            {g.label ? (
              <p className="text-muted-foreground">
                {g.concepts.map((c) => c.name).join(" · ")}. {g.example}
              </p>
            ) : null}
          </li>
        ))}
      </ul>
      {unnamed ? (
        <Button
          type="button"
          size="sm"
          variant="outline"
          disabled={busy}
          onClick={() => void name()}
        >
          {busy ? "Naming…" : "Name these groups"}
        </Button>
      ) : null}
      {failed ? (
        <p className="text-muted-foreground text-xs">Could not name them right now.</p>
      ) : null}
    </section>
  );
}
