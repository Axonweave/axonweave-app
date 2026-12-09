"use client";

import { useEffect, useState } from "react";
import { energyApi, type Energy } from "@/lib/api/intelligence/learner-model";
import { useFlags } from "../shared/use-flags";

/** Today's energy tap and its advice. Null while the feature is off or loading. */
export function useEnergy(): Energy | null {
  const { isOn } = useFlags();
  const on = isOn("learner_model.energy_checkin");
  const [energy, setEnergy] = useState<Energy | null>(null);

  useEffect(() => {
    if (!on) return;
    let live = true;
    energyApi
      .current()
      .then((e) => {
        if (live) setEnergy(e);
      })
      .catch(() => {});
    return () => {
      live = false;
    };
  }, [on]);

  return on ? energy : null;
}
