"use client";

import Link from "next/link";
import { useState } from "react";
import { Button } from "@/components/ui/button";
import { sessionApi, type ComposedSession } from "@/lib/api/intelligence/experience";
import { useFlags } from "../shared/use-flags";

const CHOICES = [15, 25, 45, 60];

/** "Start a N-minute session": a warm-up, practice, something new and a wrap-up, fitted to the
 *  minutes you have and how much energy you said you have. Nothing is scheduled. Hidden while off. */
export function SessionComposer() {
  const { isOn } = useFlags();
  const [minutes, setMinutes] = useState(25);
  const [session, setSession] = useState<ComposedSession | null>(null);
  const [busy, setBusy] = useState(false);
  const [failed, setFailed] = useState(false);

  if (!isOn("experience.session_composer")) return null;

  async function start() {
    setBusy(true);
    setFailed(false);
    try {
      setSession(await sessionApi.build(minutes));
    } catch {
      setFailed(true);
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="space-y-2 rounded-lg border p-4" aria-label="Study session">
      <h2 className="text-base font-semibold">Start a session</h2>
      <div className="flex flex-wrap items-center gap-2">
        <label htmlFor="session-minutes" className="sr-only">
          Minutes
        </label>
        <select
          id="session-minutes"
          className="border-input bg-background rounded-md border px-2 py-1 text-sm"
          value={minutes}
          onChange={(e) => setMinutes(Number(e.target.value))}
        >
          {CHOICES.map((m) => (
            <option key={m} value={m}>
              {m} minutes
            </option>
          ))}
        </select>
        <Button size="sm" disabled={busy} onClick={() => void start()}>
          {busy ? "Planning…" : `Start a ${minutes}-minute session`}
        </Button>
      </div>
      {failed ? <p className="text-destructive text-sm">Could not build a session.</p> : null}
      {session ? (
        <>
          <ol className="list-decimal space-y-1 pl-5 text-sm">
            {session.steps.map((s) => (
              <li key={s.kind}>
                <Link href={s.href} className="underline underline-offset-2">
                  {s.title}
                </Link>{" "}
                <span className="text-muted-foreground">{s.minutes} min</span>
              </li>
            ))}
          </ol>
          {session.minutes < session.asked ? (
            <p className="text-muted-foreground text-xs">
              Shortened to {session.minutes} minutes to match your energy today.
            </p>
          ) : null}
        </>
      ) : null}
    </section>
  );
}
