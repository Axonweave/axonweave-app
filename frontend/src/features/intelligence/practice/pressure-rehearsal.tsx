"use client";

import { useEffect, useRef, useState } from "react";
import { Button } from "@/components/ui/button";
import { newIdempotencyKey, revisionApi } from "@/lib/api/revision";
import { pressureApi, type PressureSet } from "@/lib/api/intelligence/practice";
import { useFlags } from "../shared/use-flags";

/** A timed set of your weakest cards. Low stakes: there is a clock but no score on you, and the
 *  debrief is calm. Hidden while the feature is off. */
export function PressureRehearsal() {
  const { isOn } = useFlags();
  const [minutes, setMinutes] = useState(10);
  const [set, setSet] = useState<PressureSet | null>(null);
  const [index, setIndex] = useState(0);
  const [shown, setShown] = useState(false);
  const [got, setGot] = useState(0);
  const [left, setLeft] = useState(0);
  const [debrief, setDebrief] = useState<string | null>(null);
  const [empty, setEmpty] = useState(false);
  const done = useRef(false);

  const total = set?.cards.length ?? 0;
  const running = set !== null && debrief === null;

  useEffect(() => {
    if (!running) return;
    const t = setInterval(() => setLeft((s) => s - 1), 1000);
    return () => clearInterval(t);
  }, [running]);

  const finished = running && (index >= total || left <= 0);
  useEffect(() => {
    if (!finished || done.current) return;
    done.current = true;
    pressureApi
      .debrief(total, got, Math.max(0, total - index))
      .then(setDebrief)
      .catch(() => setDebrief("Done. Take a breath."));
  }, [finished, total, got, index]);

  if (!isOn("practice.pressure_rehearsal")) return null;

  async function start() {
    const s = await pressureApi.get(minutes).catch(() => null);
    done.current = false;
    setDebrief(null);
    setIndex(0);
    setGot(0);
    setShown(false);
    setEmpty(!s || s.cards.length === 0);
    setSet(s && s.cards.length > 0 ? s : null);
    setLeft(s ? s.minutes * 60 : 0);
  }

  async function rate(ok: boolean) {
    const card = set?.cards[index];
    if (!card) return;
    if (ok) setGot((g) => g + 1);
    setShown(false);
    setIndex((i) => i + 1);
    await revisionApi
      .review(card.id, { rating: ok ? "good" : "again", idempotency_key: newIdempotencyKey() })
      .catch(() => {});
  }

  const card = set?.cards[index];
  return (
    <section className="space-y-2 rounded-lg border p-4" aria-label="Timed practice">
      <h2 className="text-base font-semibold">Timed practice</h2>
      {!set || debrief !== null ? (
        <>
          {debrief ? (
            <p role="status" className="text-sm">
              {debrief}
            </p>
          ) : (
            <p className="text-muted-foreground text-xs">
              A short, low-stakes round on the cards you are weakest on.
            </p>
          )}
          <div className="flex items-center gap-2">
            <label htmlFor="pressure-minutes" className="sr-only">
              Minutes
            </label>
            <select
              id="pressure-minutes"
              className="border-input bg-background rounded-md border px-2 py-1 text-sm"
              value={minutes}
              onChange={(e) => setMinutes(Number(e.target.value))}
            >
              {[5, 10, 15, 20].map((m) => (
                <option key={m} value={m}>
                  {m} minutes
                </option>
              ))}
            </select>
            <Button size="sm" onClick={() => void start()}>
              {debrief ? "Go again" : "Start"}
            </Button>
          </div>
          {empty ? (
            <p className="text-muted-foreground text-xs">
              No reviewed cards to rehearse yet. Do some revision first.
            </p>
          ) : null}
        </>
      ) : card && left > 0 ? (
        <>
          <p className="text-muted-foreground text-xs" aria-live="off">
            {Math.floor(left / 60)}:{String(left % 60).padStart(2, "0")} left · card {index + 1} of{" "}
            {total}
          </p>
          <p className="text-sm font-medium">{card.front}</p>
          {shown ? (
            <>
              <p className="text-sm">{card.back}</p>
              <div className="flex gap-2">
                <Button size="sm" onClick={() => void rate(true)}>
                  Got it
                </Button>
                <Button size="sm" variant="outline" onClick={() => void rate(false)}>
                  Not yet
                </Button>
              </div>
            </>
          ) : (
            <Button size="sm" variant="outline" onClick={() => setShown(true)}>
              Show answer
            </Button>
          )}
        </>
      ) : null}
    </section>
  );
}
