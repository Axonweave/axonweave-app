"use client";

import { useEffect, useState } from "react";
import { calibrationApi, type Calibration } from "@/lib/api/intelligence/learner-model";
import { useFlags } from "../shared/use-flags";

/** A small calibration view: does how sure you feel match how often you are right? */
export function CalibrationCard() {
  const { isOn } = useFlags();
  const on = isOn("learner_model.calibration");
  const [data, setData] = useState<Calibration | null>(null);

  useEffect(() => {
    if (!on) return;
    let live = true;
    calibrationApi
      .view()
      .then((d) => {
        if (live) setData(d);
      })
      .catch(() => {});
    return () => {
      live = false;
    };
  }, [on]);

  if (!on || !data) return null;
  return (
    <section className="space-y-1 rounded-lg border p-4" aria-labelledby="calibration-title">
      <h2 id="calibration-title" className="text-base font-semibold">
        How sure you feel vs how right you are
      </h2>
      {data.basis === "too_little_data" ? (
        <p className="text-muted-foreground text-sm">
          Tap Sure, Unsure or Guess before a few more recalls and this view will fill in (
          {data.answers} so far).
        </p>
      ) : (
        <ul className="text-sm">
          <li>
            When you feel sure you are wrong {Math.round((data.sure_wrong_rate ?? 0) * 100)}% of the
            time.
          </li>
          <li>
            When you feel unsure you are right {Math.round((data.unsure_right_rate ?? 0) * 100)}% of
            the time.
          </li>
          {data.overconfident ? (
            <li>You are often sure and wrong, so the tutor will check your thinking first.</li>
          ) : null}
          {data.underconfident ? <li>You know more than you think.</li> : null}
        </ul>
      )}
    </section>
  );
}
