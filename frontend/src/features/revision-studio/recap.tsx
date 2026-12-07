"use client";

import { useEffect, useState } from "react";
import { studioApi, type StudioOverview, type StudioTopic } from "@/lib/api/revision-studio";
import { cn } from "@/lib/utils";
import { STATE_META, STATE_ORDER, StateTag } from "./state-meta";

type Length = "30s" | "5m" | "full";
const LENGTHS: { id: Length; label: string }[] = [
  { id: "30s", label: "30 seconds" },
  { id: "5m", label: "5 minutes" },
  { id: "full", label: "Full detail" },
];

/** Three recap lengths, built only from what the API returns (nothing is invented). */
export function Recap({
  overview,
  subjectId,
  selectedTopicId,
}: {
  overview: StudioOverview;
  subjectId: string;
  selectedTopicId: string | null;
}) {
  const [length, setLength] = useState<Length>("30s");
  return (
    <section aria-labelledby="studio-recap" className="space-y-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h3 id="studio-recap" className="text-foreground text-lg font-semibold">
          Recap
        </h3>
        <div
          role="group"
          aria-label="Recap length"
          className="border-border flex rounded-lg border p-0.5"
        >
          {LENGTHS.map((l) => (
            <button
              key={l.id}
              type="button"
              aria-pressed={length === l.id}
              onClick={() => setLength(l.id)}
              className={cn(
                "focus-visible:ring-ring/50 rounded-md px-2.5 py-1 text-sm focus-visible:ring-3 focus-visible:outline-none",
                length === l.id
                  ? "bg-primary text-primary-foreground"
                  : "text-muted-foreground hover:text-foreground",
              )}
            >
              {l.label}
            </button>
          ))}
        </div>
      </div>
      {length === "30s" ? <Quick overview={overview} /> : null}
      {length === "5m" ? (
        <Medium subjectId={subjectId} overview={overview} topicId={selectedTopicId} />
      ) : null}
      {length === "full" ? <Full overview={overview} subjectId={subjectId} /> : null}
    </section>
  );
}

function totals(overview: StudioOverview) {
  const sum = { remembered: 0, shaky: 0, forgotten: 0, not_tested: 0 };
  for (const t of overview.topics) for (const s of STATE_ORDER) sum[s] += t.mastery.counts[s] ?? 0;
  return sum;
}

function Quick({ overview }: { overview: StudioOverview }) {
  const sum = totals(overview);
  return (
    <div className="border-border bg-card space-y-3 rounded-xl border p-4">
      <p className="text-foreground text-sm">
        This subject has {overview.topics.length}{" "}
        {overview.topics.length === 1 ? "topic" : "topics"} and {overview.note_count} notes.{" "}
        {sum.remembered} remembered, {sum.shaky} shaky, {sum.forgotten} forgotten and{" "}
        {sum.not_tested} not tested yet.
      </p>
      <ul className="space-y-1 text-sm">
        {overview.topics.map((t) => (
          <li key={t.id} className="flex flex-wrap items-baseline gap-x-2">
            <span className="text-foreground font-medium">{t.title}</span>
            <span className="text-muted-foreground">
              {t.mastery.needs_review > 0
                ? `${t.mastery.needs_review} of ${t.note_count} need review`
                : (t.mastery.counts.not_tested ?? 0) === t.note_count
                  ? "not tested yet"
                  : "nothing to review"}
            </span>
          </li>
        ))}
      </ul>
    </div>
  );
}

function useTopic(subjectId: string, topicId: string | null) {
  const [topic, setTopic] = useState<StudioTopic | null>(null);
  const [failed, setFailed] = useState(false);
  useEffect(() => {
    if (!topicId) return;
    let cancelled = false;
    // eslint-disable-next-line react-hooks/set-state-in-effect
    setFailed(false);
    studioApi
      .topic(subjectId, topicId)
      .then((t) => !cancelled && setTopic(t))
      .catch(() => !cancelled && setFailed(true));
    return () => {
      cancelled = true;
    };
  }, [subjectId, topicId]);
  return { topic: topicId ? topic : null, failed };
}

function sources(topic: StudioTopic): string[] {
  const seen = new Set<string>();
  for (const n of topic.notes) {
    if (!n.source) continue;
    const where = n.source.page_number
      ? `, page ${n.source.page_number}`
      : n.source.slide_number
        ? `, slide ${n.source.slide_number}`
        : "";
    seen.add(`${n.source.document_name}${where}`);
  }
  return [...seen];
}

function Medium({
  overview,
  subjectId,
  topicId,
}: {
  overview: StudioOverview;
  subjectId: string;
  topicId: string | null;
}) {
  const { topic, failed } = useTopic(subjectId, topicId);
  if (!topicId) {
    return (
      <p className="border-border bg-card text-muted-foreground rounded-xl border p-4 text-sm">
        Open a topic from the map to get its five-minute recap. {overview.topics.length} topics are
        available.
      </p>
    );
  }
  if (failed) return <p className="text-destructive text-sm">Could not load this topic’s recap.</p>;
  if (!topic) return <p className="text-muted-foreground text-sm">Loading the recap…</p>;
  const pages = sources(topic);
  return (
    <div className="border-border bg-card space-y-3 rounded-xl border p-4">
      <h4 className="text-foreground font-semibold">{topic.title}</h4>
      <p className="text-muted-foreground text-sm">
        {topic.mastery.needs_review} of {topic.notes.length} notes need review.{" "}
        {topic.layout_reason}.
      </p>
      <div>
        <h5 className="text-foreground text-sm font-medium">Key concepts</h5>
        <ul className="mt-1 space-y-1 text-sm">
          {topic.notes.map((n) => (
            <li key={n.id}>
              <span className="text-foreground font-medium">{n.title}</span>
              <span className="text-muted-foreground"> · {n.body} </span>
              <StateTag state={n.state} />
            </li>
          ))}
        </ul>
      </div>
      {pages.length > 0 ? (
        <div>
          <h5 className="text-foreground text-sm font-medium">Source pages</h5>
          <ul className="text-muted-foreground mt-1 list-disc pl-5 text-sm">
            {pages.map((p) => (
              <li key={p}>{p}</li>
            ))}
          </ul>
        </div>
      ) : null}
    </div>
  );
}

function Full({ overview, subjectId }: { overview: StudioOverview; subjectId: string }) {
  return (
    <div className="space-y-2">
      {overview.topics.map((t) => (
        <FullTopic key={t.id} subjectId={subjectId} topicId={t.id} title={t.title} />
      ))}
    </div>
  );
}

function FullTopic({
  subjectId,
  topicId,
  title,
}: {
  subjectId: string;
  topicId: string;
  title: string;
}) {
  const [open, setOpen] = useState(false);
  const { topic, failed } = useTopic(subjectId, open ? topicId : null);
  return (
    <details
      className="border-border bg-card rounded-xl border p-3"
      onToggle={(e) => setOpen((e.currentTarget as HTMLDetailsElement).open)}
    >
      <summary className="text-foreground cursor-pointer text-sm font-semibold">{title}</summary>
      {open && failed ? (
        <p className="text-destructive mt-2 text-sm">Could not load this topic.</p>
      ) : null}
      {open && !topic && !failed ? (
        <p className="text-muted-foreground mt-2 text-sm">Loading…</p>
      ) : null}
      {topic ? (
        <ul className="mt-3 space-y-2">
          {topic.notes.map((n) => {
            const pct = n.mastery_estimate === null ? null : Math.round(n.mastery_estimate * 100);
            return (
              <li key={n.id} className="text-sm">
                <div className="flex items-center justify-between gap-2">
                  <span className="text-foreground font-medium">{n.title}</span>
                  <StateTag state={n.state} />
                </div>
                <div
                  role="img"
                  aria-label={pct === null ? "No mastery score yet" : `Mastery ${pct} percent`}
                  className="bg-muted mt-1 h-1.5 overflow-hidden rounded-full"
                >
                  <div
                    className={cn("h-full", STATE_META[n.state].bar)}
                    style={{ width: `${pct ?? 0}%` }}
                  />
                </div>
                <p className="text-muted-foreground mt-0.5 text-xs">
                  {pct === null
                    ? "No quiz, flashcard or recall result yet."
                    : `Mastery estimate ${pct}%`}
                </p>
              </li>
            );
          })}
        </ul>
      ) : null}
    </details>
  );
}
