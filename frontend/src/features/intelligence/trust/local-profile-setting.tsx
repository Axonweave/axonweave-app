"use client";

import { useEffect, useState } from "react";
import { Button } from "@/components/ui/button";
import { localProfileApi, type TrustLocalProfile } from "@/lib/api/intelligence/trust";
import { clearLocalProfile } from "../shared/local-profile-store";
import { resetGate } from "../shared/event-sender";
import { useFlags } from "../shared/use-flags";

/** Settings: build your study profile on this device. While on, study marks stay here and only a
 *  number per day is sent. Off by default. */
export function LocalProfileSetting() {
  const { isOn } = useFlags();
  const on = isOn("trust.local_profile");
  const [data, setData] = useState<TrustLocalProfile | null>(null);
  const [busy, setBusy] = useState(false);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    if (!on) return;
    let live = true;
    localProfileApi
      .get()
      .then((d) => {
        if (live) setData(d);
      })
      .catch(() => {});
    return () => {
      live = false;
    };
  }, [on]);

  if (!on || !data) return null;

  async function change(action: () => Promise<TrustLocalProfile | unknown>) {
    setBusy(true);
    setFailed(false);
    try {
      await action();
      resetGate();
      setData(await localProfileApi.get());
    } catch {
      setFailed(true);
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="space-y-2 rounded-lg border p-4" aria-label="Local-first profile">
      <h3 className="text-base font-semibold">Keep my study profile on this device</h3>
      <p className="text-muted-foreground text-sm">
        When on, the marks of how you study stay in this browser and the server only gets a count
        per day. The server then stores no new detailed study events for you, so features that learn
        from those events stop getting new data. Marks made on other devices are not included. Off
        by default.
      </p>
      <label className="flex items-center gap-2 text-sm">
        <input
          type="checkbox"
          checked={data.enabled}
          disabled={busy}
          onChange={(e) => void change(() => localProfileApi.setEnabled(e.target.checked))}
        />
        Build my profile on this device
      </label>
      {data.enabled && data.days.length > 0 ? (
        <p className="text-muted-foreground text-xs">
          The server holds {data.days.length} daily count{data.days.length === 1 ? "" : "s"}, for
          example {data.days[0]?.events} on {data.days[0]?.day}.
        </p>
      ) : null}
      {data.days.length > 0 ? (
        <Button
          size="sm"
          variant="outline"
          disabled={busy}
          onClick={() =>
            void change(async () => {
              await localProfileApi.deleteDays();
              clearLocalProfile();
            })
          }
        >
          Delete the daily counts
        </Button>
      ) : null}
      {failed ? <p className="text-destructive text-sm">That did not work. Try again.</p> : null}
    </section>
  );
}
