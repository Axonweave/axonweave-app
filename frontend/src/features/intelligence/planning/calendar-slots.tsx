"use client";

import { useCallback, useEffect, useState } from "react";
import { Button } from "@/components/ui/button";
import { calendarApi, type CalendarSummary, type FreeSlots } from "@/lib/api/intelligence/planning";
import { useFlags } from "../shared/use-flags";

const MAX_BYTES = 300_000;

function when(iso: string): string {
  return new Date(iso).toLocaleString(undefined, {
    weekday: "short",
    day: "numeric",
    month: "short",
    hour: "2-digit",
    minute: "2-digit",
  });
}

/** Upload a calendar (.ics) and see study slots that avoid your busy times. The file is read in
 *  your browser; only busy and free times are kept, never titles or places. Hidden while off. */
export function CalendarSlots() {
  const { isOn } = useFlags();
  const on = isOn("planning.calendar");
  const [slots, setSlots] = useState<FreeSlots | null>(null);
  const [summary, setSummary] = useState<CalendarSummary | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(() => {
    calendarApi
      .slots(30)
      .then(setSlots)
      .catch(() => {});
  }, []);

  useEffect(() => {
    if (on) load();
  }, [on, load]);

  if (!on) return null;

  async function pick(file: File | undefined) {
    setError(null);
    if (!file) return;
    if (file.size > MAX_BYTES) {
      setError("That file is too large (limit about 300 KB).");
      return;
    }
    try {
      setSummary(await calendarApi.upload(await file.text()));
      load();
    } catch {
      setError("That does not look like a calendar (.ics) file.");
    }
  }

  async function forget() {
    await calendarApi.remove().catch(() => {});
    setSummary(null);
    setSlots({ has_calendar: false, slots: [] });
  }

  return (
    <section className="space-y-2 rounded-lg border p-4" aria-label="Study slots">
      <h2 className="text-base font-semibold">Study slots in your free time</h2>
      <div className="flex flex-wrap items-center gap-2 text-sm">
        <label htmlFor="ics-file" className="sr-only">
          Calendar file (.ics)
        </label>
        <input
          id="ics-file"
          type="file"
          accept=".ics,text/calendar"
          onChange={(e) => void pick(e.target.files?.[0])}
        />
        {slots?.has_calendar ? (
          <Button type="button" size="sm" variant="outline" onClick={() => void forget()}>
            Forget my calendar
          </Button>
        ) : null}
      </div>
      {error ? (
        <p role="alert" className="text-destructive text-sm">
          {error}
        </p>
      ) : null}
      {summary && summary.ignored_recurring > 0 ? (
        <p className="text-muted-foreground text-xs">
          {summary.ignored_recurring} repeating events were not counted as busy.
        </p>
      ) : null}
      {slots && slots.slots.length > 0 ? (
        <ul className="space-y-1 text-sm">
          {slots.slots.map((s) => (
            <li key={s.starts_at}>
              {when(s.starts_at)} to{" "}
              {new Date(s.ends_at).toLocaleTimeString(undefined, {
                hour: "2-digit",
                minute: "2-digit",
              })}
              {s.fit >= 0.99 ? " (your usual study time)" : ""}
            </li>
          ))}
        </ul>
      ) : slots?.has_calendar ? (
        <p className="text-sm">No free 30-minute slots found this week.</p>
      ) : (
        <p className="text-muted-foreground text-xs">
          Add a calendar file to see suggested times. Only busy and free times are kept.
        </p>
      )}
    </section>
  );
}
