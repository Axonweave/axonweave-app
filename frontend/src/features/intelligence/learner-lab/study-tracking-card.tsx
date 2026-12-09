"use client";

import { useCallback, useEffect, useState } from "react";
import { Button } from "@/components/ui/button";
import { ConfirmDialog } from "@/components/ui/confirm-dialog";
import { useToast } from "@/hooks/use-toast";
import { useFlags } from "../shared/use-flags";
import {
  learnerLabApi,
  type LearnerLabProfile,
  type LearnerLabSettings,
} from "@/lib/api/intelligence/learner-lab";

/** "Learn from how I study": the one place a learner allows, stops, reviews or erases study
 *  tracking. Shown only when the server has the feature switched on. */
export function StudyTrackingCard() {
  const { toast } = useToast();
  const { isOn } = useFlags();
  const [settings, setSettings] = useState<LearnerLabSettings | null>(null);
  const [profile, setProfile] = useState<LearnerLabProfile | null>(null);
  const [busy, setBusy] = useState(false);
  const [confirmDelete, setConfirmDelete] = useState(false);

  const load = useCallback(() => {
    return learnerLabApi
      .settings()
      .then(async (s) => {
        setSettings(s);
        setProfile(s.available && s.event_count > 0 ? await learnerLabApi.profile() : null);
      })
      .catch(() => setSettings(null));
  }, []);

  useEffect(() => {
    let live = true;
    learnerLabApi
      .settings()
      .then(async (s) => {
        const p = s.available && s.event_count > 0 ? await learnerLabApi.profile() : null;
        if (live) {
          setSettings(s);
          setProfile(p);
        }
      })
      .catch(() => {});
    return () => {
      live = false;
    };
  }, []);

  if (!isOn("learner_lab.event_log") || !settings || !settings.available) return null;

  async function toggle(next: boolean) {
    setBusy(true);
    try {
      setSettings(await learnerLabApi.setTracking(next));
      toast({ title: next ? "Study tracking is on" : "Study tracking is off" });
    } catch {
      toast({ title: "Error", description: "Could not save this choice.", variant: "destructive" });
    } finally {
      setBusy(false);
    }
  }

  async function erase() {
    setBusy(true);
    try {
      await learnerLabApi.deleteAll();
      toast({ title: "Your study history was deleted" });
      await load();
    } catch {
      toast({
        title: "Error",
        description: "Could not delete your history.",
        variant: "destructive",
      });
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="space-y-4 rounded-lg border p-4" aria-labelledby="study-tracking-title">
      <div>
        <h2 id="study-tracking-title" className="text-base font-semibold">
          Learn from how I study
        </h2>
        <p className="text-muted-foreground text-sm">
          When this is on, Axonweave remembers when you answer, recall or ask for help, and how long
          it takes, never what you typed. It uses this to describe your study habits. It is off
          until you turn it on, and you can delete everything at any time.
        </p>
      </div>
      <label className="flex items-center gap-2 text-sm">
        <input
          type="checkbox"
          checked={settings.tracking_enabled}
          disabled={busy}
          onChange={(e) => void toggle(e.target.checked)}
        />
        Learn from how I study
      </label>
      {profile && profile.event_count > 0 && (
        <p className="text-sm" data-testid="study-tracking-summary">
          {profile.summary}{" "}
          <span className="text-muted-foreground">({profile.event_count} events recorded)</span>
        </p>
      )}
      <Button
        type="button"
        variant="outline"
        disabled={busy || settings.event_count === 0}
        onClick={() => setConfirmDelete(true)}
      >
        Delete my study history
      </Button>
      <ConfirmDialog
        open={confirmDelete}
        onOpenChange={setConfirmDelete}
        title="Delete your study history?"
        description="Every recorded study event is permanently removed. This cannot be undone."
        confirmLabel="Delete"
        destructive
        onConfirm={() => void erase()}
      />
    </section>
  );
}
