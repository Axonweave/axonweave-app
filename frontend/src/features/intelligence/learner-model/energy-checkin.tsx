"use client";

import { useState } from "react";
import { Button } from "@/components/ui/button";
import { energyApi } from "@/lib/api/intelligence/learner-model";
import { useFlags } from "../shared/use-flags";
import { useEnergy } from "./use-energy";

const SKIPPED = "axonweave.energy.skipped"; // per browser tab session; a skip is not remembered longer

function skipped(): boolean {
  try {
    return sessionStorage.getItem(SKIPPED) === "1";
  } catch {
    return false;
  }
}

/** A tiny, skippable 1 to 5 "how do you feel?" tap at the start of a session. Never required.
 *  Renders nothing while the feature is off, once answered today, or after a skip. */
export function EnergyCheckin() {
  const { isOn } = useFlags();
  const energy = useEnergy();
  const [done, setDone] = useState(false);

  // Shown only when the feature is on, nothing was tapped today, and it was not skipped or answered.
  if (!isOn("learner_model.energy_checkin") || !energy || energy.level !== null) return null;
  if (done || skipped()) return null;

  function skip() {
    try {
      sessionStorage.setItem(SKIPPED, "1");
    } catch {
      // storage may be blocked; the prompt simply returns next load
    }
    setDone(true);
  }

  async function pick(level: number) {
    setDone(true);
    await energyApi.save(level).catch(() => {});
  }

  return (
    <div
      role="group"
      aria-label="How do you feel?"
      className="bg-background fixed top-4 right-4 z-40 space-y-2 rounded-lg border p-3 shadow"
    >
      <p className="text-sm">How do you feel? (1 tired, 5 great)</p>
      <div className="flex items-center gap-1">
        {[1, 2, 3, 4, 5].map((n) => (
          <Button key={n} type="button" size="sm" variant="outline" onClick={() => void pick(n)}>
            {n}
          </Button>
        ))}
        <Button type="button" size="sm" variant="ghost" onClick={skip}>
          Skip
        </Button>
      </div>
    </div>
  );
}
