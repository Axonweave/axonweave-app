"use client";

import { useEffect, useState } from "react";
import { experienceApi, type TodayScreen } from "@/lib/api/intelligence/experience";
import { useFlags } from "../shared/use-flags";

/** The Today ranking, or null while the feature is off or loading. */
export function useToday(flag = "experience.today_screen"): TodayScreen | null {
  const { isOn } = useFlags();
  const on = isOn(flag) && isOn("experience.today_screen");
  const [data, setData] = useState<TodayScreen | null>(null);

  useEffect(() => {
    if (!on) return;
    let live = true;
    experienceApi
      .today()
      .then((d) => {
        if (live) setData(d);
      })
      .catch(() => {});
    return () => {
      live = false;
    };
  }, [on]);

  return on ? data : null;
}
