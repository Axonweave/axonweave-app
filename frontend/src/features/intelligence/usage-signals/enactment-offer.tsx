"use client";

import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { Button } from "@/components/ui/button";
import { enactmentApi } from "@/lib/api/intelligence/usage-signals";
import { useFlags } from "../shared/use-flags";

const CHECK_MS = 5 * 60 * 1000; // how often to ask while the tab is open

/** A gentle, dismissible offer of a short recall after reading explanations without practising.
 *  The server decides and limits it to one offer per session; this only shows it. */
export function EnactmentOffer() {
  const { isOn } = useFlags();
  const on = isOn("usage_signals.enactment_gap");
  const [show, setShow] = useState(false);
  const router = useRouter();

  useEffect(() => {
    if (!on) return;
    const ask = () => {
      if (document.visibilityState !== "visible") return;
      enactmentApi
        .check()
        .then((d) => {
          if (d.offer) setShow(true);
        })
        .catch(() => {});
    };
    const timer = setInterval(ask, CHECK_MS);
    return () => clearInterval(timer);
  }, [on]);

  if (!on || !show) return null;
  return (
    <div
      role="status"
      className="bg-background fixed right-4 bottom-4 z-40 max-w-sm space-y-2 rounded-lg border p-4 shadow"
    >
      <p className="text-sm">
        You have been reading for a while. Want a quick recall to lock it in?
      </p>
      <div className="flex gap-2">
        <Button
          size="sm"
          onClick={() => {
            setShow(false);
            router.push("/revision-studio");
          }}
        >
          Try a recall
        </Button>
        <Button size="sm" variant="ghost" onClick={() => setShow(false)}>
          Not now
        </Button>
      </div>
    </div>
  );
}
