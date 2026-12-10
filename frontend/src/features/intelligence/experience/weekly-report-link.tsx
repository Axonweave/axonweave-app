"use client";

import Link from "next/link";
import { useFlags } from "../shared/use-flags";

/** A link to the weekly report from the dashboard. Hidden while the feature is off. */
export function WeeklyReportLink() {
  const { isOn } = useFlags();
  if (!isOn("experience.weekly_report")) return null;
  return (
    <p className="text-sm">
      <Link href="/weekly-report" className="underline underline-offset-2">
        See your week
      </Link>
    </p>
  );
}
