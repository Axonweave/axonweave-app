"use client";

import { Play, RefreshCw, Sparkles } from "lucide-react";
import Link from "next/link";
import { useCallback, useEffect, useRef, useState } from "react";
import { Button } from "@/components/ui/button";
import { EmptyState } from "@/components/ui/empty-state";
import { ErrorDisplay } from "@/components/ui/error-display";
import { LoadingSpinner } from "@/components/ui/loading";
import { studioApi, type StudioOverview } from "@/lib/api/revision-studio";
import { cn } from "@/lib/utils";
import { OverviewMap } from "./overview-map";
import { Recap } from "./recap";
import { SessionRunner } from "./session-runner";
import { Misconceptions } from "@/features/intelligence/learner-model/misconceptions";
import { MixUpPairs } from "@/features/intelligence/learner-model/mixup-pairs";
import { RevisionPlanCard } from "@/features/intelligence/learner-lab/revision-plan-card";
import { TopicBoard, type StudioMode } from "./topic-board";
import { useRefetchOnFocus } from "./use-refetch-on-focus";

const POLL_MS = 6000;
const MAX_POLLS = 12;
const VISIT_DELAY_MS = 3000;

/** The Revision Studio of one subject: topic map, topic boards, recall mode and recaps. */
export function RevisionStudio({
  subjectId,
  graphHref,
  revisionHref,
}: {
  subjectId: string;
  /** Where the learner generates the knowledge graph the studio is built from. */
  graphHref: string;
  /** Where flashcards and quizzes live (suggested after a session). */
  revisionHref: string;
}) {
  const [overview, setOverview] = useState<StudioOverview | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [tick, setTick] = useState(0);
  const [selected, setSelected] = useState<string | null>(null);
  const [mode, setMode] = useState<StudioMode>("read");
  const [guided, setGuided] = useState(false);
  const [building, setBuilding] = useState(false);
  const [notice, setNotice] = useState<string | null>(null);
  // "New since you last visited" is read from the first load and kept until dismissed
  const [fresh, setFresh] = useState<{ count: number; topicId: string | null } | null>(null);
  const seenFirstLoad = useRef(false);
  const reload = useCallback(() => setTick((n) => n + 1), []);
  useRefetchOnFocus(reload);

  useEffect(() => {
    let cancelled = false;
    studioApi
      .overview(subjectId)
      .then((o) => {
        if (cancelled) return;
        setOverview(o);
        setError(null);
        if (!seenFirstLoad.current) {
          seenFirstLoad.current = true;
          if (o.new_since_visit > 0) {
            setFresh({ count: o.new_since_visit, topicId: o.first_new_topic_id });
          }
        }
      })
      .catch(() => {
        if (!cancelled) setError("Could not load the Revision Studio.");
      });
    return () => {
      cancelled = true;
    };
  }, [subjectId, tick]);

  // Looking at the studio for a moment counts as a visit; later "new" counts start from here.
  const built = overview?.built ?? false;
  useEffect(() => {
    if (!built) return;
    const id = window.setTimeout(() => {
      studioApi.visit(subjectId).catch(() => undefined);
    }, VISIT_DELAY_MS);
    return () => window.clearTimeout(id);
  }, [built, subjectId]);

  // While a worker is still writing notes, check back a few times
  const updating = overview?.updating ?? false;
  useEffect(() => {
    if (!updating) return;
    let polls = 0;
    const id = window.setInterval(() => {
      polls += 1;
      if (polls > MAX_POLLS) window.clearInterval(id);
      else reload();
    }, POLL_MS);
    return () => window.clearInterval(id);
  }, [updating, reload]);

  const build = async () => {
    setBuilding(true);
    setNotice(null);
    try {
      const r = await studioApi.refresh(subjectId);
      if (r.topics === 0) setNotice("There are no concepts in this subject’s knowledge graph yet.");
      reload();
    } catch {
      setNotice("Could not build the Revision Studio. Try again in a moment.");
    } finally {
      setBuilding(false);
    }
  };

  const open = (topicId: string) => {
    setGuided(false);
    setSelected(topicId);
  };

  if (error && !overview) {
    return <ErrorDisplay title="Could not load" message={error} onRetry={reload} />;
  }
  if (!overview) {
    return (
      <div className="flex min-h-[200px] items-center justify-center" aria-busy="true">
        <LoadingSpinner />
      </div>
    );
  }

  if (!overview.built || overview.topics.length === 0) {
    return (
      <div className="border-border rounded-xl border">
        <EmptyState
          title="Build your Revision Studio"
          description="The studio turns this subject’s knowledge graph into topic boards of one-line notes. Generate the knowledge graph first if you have not yet."
          action={
            <div className="flex flex-wrap items-center justify-center gap-2">
              <Button onClick={() => void build()} disabled={building}>
                {building ? "Building…" : "Build Revision Studio"}
              </Button>
              <Link href={graphHref} className="text-primary text-sm underline underline-offset-2">
                Open the knowledge graph
              </Link>
            </div>
          }
        />
        {notice ? (
          <p role="status" className="text-muted-foreground pb-4 text-center text-sm">
            {notice}
          </p>
        ) : null}
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {fresh ? (
        <div
          role="status"
          className="border-info/40 bg-info/10 text-foreground flex flex-wrap items-center justify-between gap-2 rounded-lg border px-3 py-2 text-sm"
        >
          <span className="flex items-center gap-2">
            <Sparkles className="text-info h-4 w-4" aria-hidden="true" />
            {fresh.count} new {fresh.count === 1 ? "note" : "notes"} since you last visited
          </span>
          <span className="flex items-center gap-2">
            {fresh.topicId ? (
              <Button
                size="sm"
                variant="outline"
                onClick={() => {
                  open(fresh.topicId!);
                  setFresh(null);
                }}
              >
                Show me
              </Button>
            ) : null}
            <Button size="sm" variant="ghost" onClick={() => setFresh(null)}>
              Dismiss
            </Button>
          </span>
        </div>
      ) : null}

      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <p className="text-foreground text-sm font-medium">
            {overview.needs_review} of {overview.note_count} notes need review
            {overview.updating ? (
              <span className="bg-info/15 text-info ml-2 inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-xs">
                <RefreshCw className="h-3 w-3" aria-hidden="true" />
                Updating
              </span>
            ) : null}
          </p>
          <p className="text-muted-foreground text-xs">
            Built from your knowledge graph.{" "}
            <Link href={graphHref} className="text-primary underline underline-offset-2">
              Open the graph
            </Link>
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <Button variant="outline" size="sm" onClick={() => void build()} disabled={building}>
            <RefreshCw aria-hidden="true" /> {building ? "Refreshing…" : "Refresh"}
          </Button>
          <Button
            size="sm"
            onClick={() => {
              setGuided(true);
              setSelected(null);
              setNotice(null);
            }}
            disabled={guided}
          >
            <Play aria-hidden="true" /> Revise weakest first
          </Button>
        </div>
      </div>

      {notice ? (
        <p role="status" className="text-muted-foreground text-sm">
          {notice}
        </p>
      ) : null}

      <RevisionPlanCard subjectId={subjectId} />
      <MixUpPairs subjectId={subjectId} />
      <Misconceptions subjectId={subjectId} />

      <OverviewMap overview={overview} selectedId={selected} onOpen={open} />

      {guided ? (
        <SessionRunner
          subjectId={subjectId}
          revisionHref={revisionHref}
          onOpenTopic={open}
          onExit={() => setGuided(false)}
          onResult={reload}
        />
      ) : null}

      {selected && !guided ? (
        <div className="space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div
              role="group"
              aria-label="Mode"
              className="border-border flex rounded-lg border p-0.5"
            >
              {(["read", "recall"] as const).map((m) => (
                <button
                  key={m}
                  type="button"
                  aria-pressed={mode === m}
                  onClick={() => setMode(m)}
                  className={cn(
                    "focus-visible:ring-ring/50 rounded-md px-3 py-1 text-sm focus-visible:ring-3 focus-visible:outline-none",
                    mode === m
                      ? "bg-primary text-primary-foreground"
                      : "text-muted-foreground hover:text-foreground",
                  )}
                >
                  {m === "read" ? "Read" : "Recall"}
                </button>
              ))}
            </div>
            <Button size="sm" variant="ghost" onClick={() => setSelected(null)}>
              Close topic
            </Button>
          </div>
          <TopicBoard
            subjectId={subjectId}
            topicId={selected}
            mode={mode}
            updating={overview.updating}
            onOpenTopic={open}
            onResult={reload}
          />
        </div>
      ) : null}

      <Recap overview={overview} subjectId={subjectId} selectedTopicId={selected} />
    </div>
  );
}
