"use client";

import Link from "next/link";
import { useFlags } from "../shared/use-flags";

/** A link to the quiet study rooms from the dashboard. Hidden while the feature is off. */
export function RoomsLink() {
  const { isOn } = useFlags();
  if (!isOn("social.rooms")) return null;
  return (
    <p className="text-sm">
      <Link href="/rooms" className="underline underline-offset-2">
        Quiet study rooms
      </Link>
    </p>
  );
}
