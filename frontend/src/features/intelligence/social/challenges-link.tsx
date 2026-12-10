"use client";

import Link from "next/link";
import { useFlags } from "../shared/use-flags";

/** A link to friend challenges from the dashboard. Hidden while the feature is off. */
export function ChallengesLink() {
  const { isOn } = useFlags();
  if (!isOn("social.challenges")) return null;
  return (
    <p className="text-sm">
      <Link href="/challenges" className="underline underline-offset-2">
        Friend challenges
      </Link>
    </p>
  );
}
