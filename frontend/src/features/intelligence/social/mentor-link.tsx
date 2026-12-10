"use client";

import Link from "next/link";
import { useFlags } from "../shared/use-flags";

/** A link to the mentor doubt list from the dashboard. Hidden while the feature is off. */
export function MentorLink() {
  const { isOn } = useFlags();
  if (!isOn("social.mentor_digest")) return null;
  return (
    <p className="text-sm">
      <Link href="/mentor" className="underline underline-offset-2">
        Share doubts with a mentor
      </Link>
    </p>
  );
}
