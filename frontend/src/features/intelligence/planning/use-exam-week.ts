"use client";

import { useEffect, useState } from "react";
import { examWeekApi, type ExamWeek } from "@/lib/api/intelligence/planning";
import { useFlags } from "../shared/use-flags";

/** Exam-week state for the nearest exam, or null while the feature is off or loading. */
export function useExamWeek(): ExamWeek | null {
  const { isOn } = useFlags();
  const on = isOn("planning.exam_week_mode");
  const [data, setData] = useState<ExamWeek | null>(null);

  useEffect(() => {
    if (!on) return;
    let live = true;
    examWeekApi
      .get()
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
