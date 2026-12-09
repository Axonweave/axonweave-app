"use client";

import { useEffect, useState } from "react";
import { Button } from "@/components/ui/button";
import { ConfirmDialog } from "@/components/ui/confirm-dialog";
import { useToast } from "@/hooks/use-toast";
import { trustApi, type TrustPrivacy } from "@/lib/api/intelligence/trust";
import { resetGate } from "../shared/event-sender";
import { useFlags } from "../shared/use-flags";

/** Everything the app records about how you study, one row per signal: a switch, how much is
 *  recorded, and a delete button. Hidden unless the feature is on. */
export function PrivacyDashboard() {
  const { toast } = useToast();
  const { isOn } = useFlags();
  const [data, setData] = useState<TrustPrivacy | null>(null);
  const [busy, setBusy] = useState(false);
  const [pending, setPending] = useState<string | null>(null);
  const on = isOn("trust.privacy_dashboard");

  useEffect(() => {
    if (!on) return;
    let live = true;
    trustApi
      .privacy()
      .then((d) => {
        if (live) setData(d);
      })
      .catch(() => {});
    return () => {
      live = false;
    };
  }, [on]);

  if (!on || !data) return null;

  async function flip(key: string, next: boolean) {
    setBusy(true);
    try {
      setData(await trustApi.switchSignal(key, next));
      resetGate();
    } catch {
      toast({ title: "Error", description: "Could not save this choice.", variant: "destructive" });
    } finally {
      setBusy(false);
    }
  }

  async function erase(key: string) {
    setBusy(true);
    try {
      await trustApi.deleteSignal(key);
      setData(await trustApi.privacy());
      toast({ title: "Deleted" });
    } catch {
      toast({ title: "Error", description: "Could not delete this data.", variant: "destructive" });
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="space-y-3 rounded-lg border p-4" aria-labelledby="privacy-title">
      <div>
        <h2 id="privacy-title" className="text-base font-semibold">
          What Axonweave records
        </h2>
        <p className="text-muted-foreground text-sm">
          {data.tracking_enabled
            ? `${data.total_recorded} events recorded. Switch off anything you do not want recorded.`
            : "Recording is off, so nothing is being recorded. Turn on “Learn from how I study” to use these."}
        </p>
      </div>
      <ul className="divide-y">
        {data.signals.map((s) => (
          <li key={s.key} className="flex flex-wrap items-center justify-between gap-2 py-2">
            <label className="flex items-center gap-2 text-sm">
              <input
                type="checkbox"
                checked={s.on}
                disabled={busy}
                onChange={(e) => void flip(s.key, e.target.checked)}
              />
              {s.description}
            </label>
            <span className="flex items-center gap-2">
              <span className="text-muted-foreground text-xs">{s.recorded} recorded</span>
              <Button
                type="button"
                size="sm"
                variant="outline"
                disabled={busy || s.recorded === 0}
                aria-label={`Delete recorded data: ${s.description}`}
                onClick={() => setPending(s.key)}
              >
                Delete
              </Button>
            </span>
          </li>
        ))}
      </ul>
      <ConfirmDialog
        open={pending !== null}
        onOpenChange={(o) => !o && setPending(null)}
        title="Delete this recorded data?"
        description="What was recorded under this signal is permanently removed."
        confirmLabel="Delete"
        destructive
        onConfirm={() => {
          if (pending) void erase(pending);
          setPending(null);
        }}
      />
    </section>
  );
}
