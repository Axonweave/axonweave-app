"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { Button } from "@/components/ui/button";
import { ErrorDisplay } from "@/components/ui/error-display";
import { LoadingSpinner } from "@/components/ui/loading";
import {
  studioApi,
  type StudioOverview,
  type StudioSession,
  type StudioSessionItem,
} from "@/lib/api/revision-studio";
import { ConfidenceTap } from "@/features/intelligence/learner-model/confidence-tap";
import type { Confidence } from "@/lib/api/revision-studio";
import { STATE_META, STATE_ORDER, StateTag } from "./state-meta";

type Result = { item: StudioSessionItem; result: "got_it" | "forgot" };

/**
 * A short guided session: the notes that need review most, a few minutes' worth, each shown in
 * Recall style, with a weak note's weak prerequisites placed before it. The order comes from the
 * backend (it uses the knowledge graph); nothing is scored here.
 */
export function SessionRunner({
  subjectId,
  revisionHref,
  onOpenTopic,
  onExit,
  onResult,
}: {
  subjectId: string;
  revisionHref: string;
  onOpenTopic: (topicId: string) => void;
  onExit: () => void;
  onResult: () => void;
}) {
  const [session, setSession] = useState<StudioSession | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [index, setIndex] = useState(0);
  const [revealed, setRevealed] = useState(false);
  const [busy, setBusy] = useState(false);
  const [confidence, setConfidence] = useState<Confidence | null>(null);
  const [results, setResults] = useState<Result[]>([]);
  const [after, setAfter] = useState<StudioOverview | null>(null);
  const [tick, setTick] = useState(0);

  useEffect(() => {
    let cancelled = false;
    studioApi
      .session(subjectId)
      .then((s) => !cancelled && setSession(s))
      .catch(() => !cancelled && setError("Could not start the session."));
    return () => {
      cancelled = true;
    };
  }, [subjectId, tick]);

  const items = session?.items ?? [];
  const done = session !== null && index >= items.length;

  useEffect(() => {
    if (!done || items.length === 0) return;
    let cancelled = false;
    studioApi
      .overview(subjectId)
      .then((o) => !cancelled && setAfter(o))
      .catch(() => undefined);
    return () => {
      cancelled = true;
    };
  }, [done, items.length, subjectId]);

  if (error) {
    return (
      <ErrorDisplay title="Could not load" message={error} onRetry={() => setTick((n) => n + 1)} />
    );
  }
  if (!session) {
    return (
      <div className="flex min-h-[160px] items-center justify-center" aria-busy="true">
        <LoadingSpinner />
      </div>
    );
  }
  if (items.length === 0) {
    return (
      <div className="border-border bg-card space-y-3 rounded-xl border p-5">
        <p className="text-foreground text-sm">Nothing needs review right now. Nice work.</p>
        <Button size="sm" variant="outline" onClick={onExit}>
          Back to the studio
        </Button>
      </div>
    );
  }

  if (done) {
    const forgot = results.filter((r) => r.result === "forgot");
    const remembered = results.length - forgot.length;
    const counts = after
      ? after.topics.reduce(
          (sum, t) => {
            for (const s of STATE_ORDER) sum[s] += t.mastery.counts[s] ?? 0;
            return sum;
          },
          { remembered: 0, shaky: 0, forgotten: 0, not_tested: 0 },
        )
      : null;
    return (
      <section
        aria-labelledby="studio-session-done"
        className="border-border bg-card space-y-4 rounded-xl border p-5"
      >
        <h3 id="studio-session-done" className="text-foreground text-lg font-semibold">
          Session finished
        </h3>
        <p className="text-sm">
          You checked {results.length} notes: {remembered} got it, {forgot.length} forgot.
        </p>
        {counts ? (
          <ul
            className="flex flex-wrap gap-x-4 gap-y-1 text-sm"
            aria-label="Where every note stands now"
          >
            {STATE_ORDER.map((s) => (
              <li key={s} className="flex items-center gap-1">
                <StateTag state={s} /> <span className="text-muted-foreground">{counts[s]}</span>
              </li>
            ))}
          </ul>
        ) : null}
        <div>
          <h4 className="text-foreground text-sm font-medium">What to do next</h4>
          {forgot.length > 0 ? (
            <div className="mt-1 space-y-2 text-sm">
              <p className="text-muted-foreground">Read these again, then recall them tomorrow:</p>
              <ul className="list-disc pl-5">
                {forgot.map((r) => (
                  <li key={r.item.note.id}>
                    <button
                      type="button"
                      className="text-primary underline underline-offset-2"
                      onClick={() => onOpenTopic(r.item.topic_id)}
                    >
                      {r.item.note.title}
                    </button>
                  </li>
                ))}
              </ul>
            </div>
          ) : (
            <p className="text-muted-foreground mt-1 text-sm">
              Test yourself with flashcards or a quiz to confirm it stuck.{" "}
              <Link href={revisionHref} className="text-primary underline underline-offset-2">
                Open Revision
              </Link>
            </p>
          )}
        </div>
        <Button size="sm" onClick={onExit}>
          Back to the studio
        </Button>
      </section>
    );
  }

  const item = items[index];
  const note = item.note;
  const meta = STATE_META[note.state];
  const minutesLeft = Math.max(1, Math.round(((items.length - index) * 30) / 60));

  const answer = async (result: "got_it" | "forgot") => {
    setBusy(true);
    try {
      await studioApi.recall(subjectId, note.id, result, confidence ?? undefined);
      setResults((r) => [...r, { item, result }]);
      onResult();
      setRevealed(false);
      setConfidence(null);
      setIndex((i) => i + 1);
    } catch {
      setError("Could not save that result. Try again.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <section aria-labelledby="studio-session-title" className="space-y-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h3 id="studio-session-title" className="text-foreground text-lg font-semibold">
          Revise weakest first
        </h3>
        <div className="flex items-center gap-3">
          <span role="status" className="text-muted-foreground text-sm">
            Note {index + 1} of {items.length} · about {minutesLeft} min left
          </span>
          <Button size="sm" variant="ghost" onClick={onExit}>
            End session
          </Button>
        </div>
      </div>
      <div className={`space-y-3 rounded-xl border-2 p-5 ${meta.card}`}>
        <p className="text-muted-foreground text-xs">
          {item.topic_title}
          {item.reason === "prerequisite" ? " · Do this first: a weaker note builds on it" : ""}
        </p>
        <div className="flex items-center justify-between gap-2">
          <h4 className="text-foreground text-base font-semibold">{note.title}</h4>
          <StateTag state={note.state} />
        </div>
        {revealed ? (
          <>
            <p className="text-foreground text-sm">{note.body}</p>
            <div className="flex items-center gap-2">
              <Button size="sm" disabled={busy} onClick={() => void answer("got_it")}>
                Got it
              </Button>
              <Button
                size="sm"
                variant="outline"
                disabled={busy}
                onClick={() => void answer("forgot")}
              >
                Forgot
              </Button>
            </div>
          </>
        ) : (
          <div className="space-y-2">
            <ConfidenceTap value={confidence} onChange={setConfidence} />
            <Button size="sm" variant="outline" onClick={() => setRevealed(true)}>
              Tap to recall
            </Button>
          </div>
        )}
      </div>
    </section>
  );
}
