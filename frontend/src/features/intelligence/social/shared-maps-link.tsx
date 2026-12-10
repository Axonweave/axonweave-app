"use client";

import Link from "next/link";
import { useFlags } from "../shared/use-flags";

/** A link to shared maps from the dashboard. Hidden while the feature is off. */
export function SharedMapsLink() {
  const { isOn } = useFlags();
  if (!isOn("social.shared_maps")) return null;
  return (
    <p className="text-sm">
      <Link href="/shared-maps" className="underline underline-offset-2">
        Shared maps
      </Link>
    </p>
  );
}
