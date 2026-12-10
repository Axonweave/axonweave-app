"use client";

import { useStudyMode } from "@/features/intelligence/shared/use-study-mode";
import { ArrowRight, HelpCircle, Pencil, RefreshCw } from "lucide-react";
import Link from "next/link";
import { useCallback, useEffect, useId, useState } from "react";
import { Button } from "@/components/ui/button";
import { query } from "@/lib/api/paged";
import { ErrorDisplay } from "@/components/ui/error-display";
import { LoadingSpinner } from "@/components/ui/loading";
import {
  LAYOUT_LABELS,
  studioApi,
  type RecallResult,
  type StudioEdge,
  type StudioLayout,
  type StudioNote,
  type StudioTopic,
} from "@/lib/api/revision-studio";
import { cn } from "@/lib/utils";
import { CARD_H, CARD_W, computeBoard, edgePoints, readingOrder } from "./board-layout";
import { NoteRewrite } from "@/features/intelligence/practice/note-rewrite";
import { FadedText } from "@/features/intelligence/practice/faded-text";
import { STATE_META, StateTag } from "./state-meta";
import { useRefetchOnFocus } from "./use-refetch-on-focus";

export type StudioMode = "read" | "recall";
const SYMMETRIC = new Set(["RELATED_TO", "CONTRASTS_WITH"]);
const LAYOUTS = Object.keys(LAYOUT_LABELS) as StudioLayout[];

export function TopicBoard({
  subjectId,
  topicId,
  mode,
  updating,
  onOpenTopic,
  onResult,
}: {
  subjectId: string;
  topicId: string;
  mode: StudioMode;
  updating: boolean;
  onOpenTopic: (topicId: string) => void;
  /** Called after a recall result is saved, so the overview colours can refresh. */
  onResult: () => void;
}) {
  useStudyMode(mode === "read" ? "reread" : null);

  const [topic, setTopic] = useState<StudioTopic | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [selected, setSelected] = useState<string | null>(null);
  const [revealed, setRevealed] = useState<Set<string>>(new Set());
  const [saved, setSaved] = useState<Set<string>>(new Set());
  const [busy, setBusy] = useState<string | null>(null);
  const [tick, setTick] = useState(0);
  const layoutId = useId();
  const whyId = useId();
  const [why, setWhy] = useState(false);
  const [rebuilding, setRebuilding] = useState(false);
  useRefetchOnFocus(() => setTick((n) => n + 1));

  useEffect(() => {
    let cancelled = false;
    // eslint-disable-next-line react-hooks/set-state-in-effect
    setError(null);
    studioApi
      .topic(subjectId, topicId)
      .then((t) => {
        if (!cancelled) setTopic(t);
      })
      .catch(() => {
        if (!cancelled) setError("Could not load this topic.");
      });
    return () => {
      cancelled = true;
    };
  }, [subjectId, topicId, tick, updating]);

  // a new topic, or switching mode, starts with everything hidden again
  useEffect(() => {
    // eslint-disable-next-line react-hooks/set-state-in-effect
    setRevealed(new Set());
    setSaved(new Set());
    setSelected(null);
  }, [topicId, mode]);

  const patchNote = useCallback((note: StudioNote) => {
    setTopic((t) => (t ? { ...t, notes: t.notes.map((n) => (n.id === note.id ? note : n)) } : t));
  }, []);

  const recall = async (note: StudioNote, result: RecallResult) => {
    setBusy(note.id);
    try {
      const out = await studioApi.recall(subjectId, note.id, result);
      patchNote(out.note);
      setTopic((t) => (t ? { ...t, mastery: out.mastery } : t));
      setSaved((s) => new Set(s).add(note.id));
      onResult();
    } catch {
      setError("Could not save that result. Try again.");
    } finally {
      setBusy(null);
    }
  };

  const changeLayout = async (value: string) => {
    try {
      setTopic(
        await studioApi.setLayout(
          subjectId,
          topicId,
          value === "" ? null : (value as StudioLayout),
        ),
      );
    } catch {
      setError("Could not change the layout.");
    }
  };

  if (error && !topic) {
    return (
      <ErrorDisplay title="Could not load" message={error} onRetry={() => setTick((n) => n + 1)} />
    );
  }
  if (!topic) {
    return (
      <div className="flex min-h-[160px] items-center justify-center" aria-busy="true">
        <LoadingSpinner />
      </div>
    );
  }

  const noteTitle = new Map(topic.notes.map((n) => [n.id, n.title]));
  const board = computeBoard(topic.layout_type, topic.notes, topic.edges, topic.sub_topics.length);
  const current = topic.notes.find((n) => n.id === selected) ?? null;
  const cardProps = {
    subjectId,
    mode,
    revealed,
    saved,
    busy,
    onOpen: (id: string) => {
      setSelected(id);
      const note = topic.notes.find((n) => n.id === id);
      if (note?.is_new) {
        studioApi
          .markSeen(subjectId, id)
          .then(patchNote)
          .catch(() => undefined);
      }
    },
    onReveal: (id: string) => setRevealed((r) => new Set(r).add(id)),
    onRecall: recall,
  };

  return (
    <section aria-labelledby="studio-topic-title" className="space-y-4">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div className="min-w-0">
          <h3 id="studio-topic-title" className="text-foreground text-lg font-semibold">
            {topic.title}
            {updating || topic.status === "stale" ? (
              <span className="bg-info/15 text-info ml-2 inline-flex items-center gap-1 rounded-full px-2 py-0.5 align-middle text-xs font-medium">
                <RefreshCw className="h-3 w-3" aria-hidden="true" />
                Updating
              </span>
            ) : null}
          </h3>
          <p className="text-muted-foreground text-sm">
            {topic.mastery.needs_review} of {topic.notes.length} notes need review
          </p>
          <p className="text-muted-foreground mt-1 text-xs">
            {topic.layout_override
              ? `You chose the ${LAYOUT_LABELS[topic.layout_type]} layout (computed: ${LAYOUT_LABELS[topic.computed_layout]}).`
              : `${LAYOUT_LABELS[topic.layout_type]}: ${topic.layout_reason}`}
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <Button
            variant="outline"
            size="sm"
            aria-expanded={why}
            aria-controls={whyId}
            onClick={() => setWhy((w) => !w)}
          >
            <HelpCircle aria-hidden="true" /> Why this map?
          </Button>
          <label htmlFor={layoutId} className="text-muted-foreground text-sm">
            Layout
          </label>
          <select
            id={layoutId}
            value={topic.layout_override ?? ""}
            onChange={(e) => void changeLayout(e.target.value)}
            className="border-border bg-background h-8 rounded-lg border px-2 text-sm"
          >
            <option value="">Automatic</option>
            {LAYOUTS.map((l) => (
              <option key={l} value={l}>
                {LAYOUT_LABELS[l]}
              </option>
            ))}
          </select>
        </div>
      </div>

      {why ? (
        <div
          id={whyId}
          role="region"
          aria-label="Why this map"
          className="border-border bg-card space-y-2 rounded-xl border p-4 text-sm"
        >
          <p>
            <span className="font-medium">Layout:</span> {LAYOUT_LABELS[topic.computed_layout]}.{" "}
            {topic.layout_reason}.
            {topic.layout_override
              ? ` You chose ${LAYOUT_LABELS[topic.layout_override]} instead.`
              : ""}
          </p>
          <div>
            <p className="font-medium">Where the notes came from</p>
            <ul className="text-muted-foreground list-disc pl-5">
              {topic.source_counts.map((s) => (
                <li key={s.document_name}>
                  {s.document_name}: {s.notes} {s.notes === 1 ? "note" : "notes"}
                </li>
              ))}
            </ul>
          </div>
          <p className="text-muted-foreground">
            Last updated {new Date(topic.updated_at).toLocaleString()}.
          </p>
          <div className="flex flex-wrap items-center gap-2">
            <Button
              size="sm"
              variant="outline"
              disabled={rebuilding}
              onClick={async () => {
                setRebuilding(true);
                try {
                  await studioApi.refresh(subjectId);
                  setTick((n) => n + 1);
                  onResult();
                } catch {
                  setError("Could not rebuild this topic.");
                } finally {
                  setRebuilding(false);
                }
              }}
            >
              <RefreshCw aria-hidden="true" /> {rebuilding ? "Rebuilding…" : "Rebuild this topic"}
            </Button>
            <span className="text-muted-foreground text-xs">
              Re-reads your knowledge graph; only changed topics are regenerated.
            </span>
          </div>
        </div>
      ) : null}

      {error ? (
        <p role="alert" className="text-destructive text-sm">
          {error}
        </p>
      ) : null}

      {/* Wide screens: the board. */}
      <div className="border-border bg-card hidden overflow-auto rounded-xl border md:block">
        <div className="relative" style={{ width: board.width, height: board.height }}>
          <svg width={board.width} height={board.height} className="absolute inset-0">
            <defs>
              <marker
                id="studio-board-arrow"
                viewBox="0 0 10 10"
                refX="9"
                refY="5"
                markerWidth="7"
                markerHeight="7"
                orient="auto-start-reverse"
              >
                <path d="M0 0 L10 5 L0 10 z" className="fill-muted-foreground" />
              </marker>
            </defs>
            {topic.edges.map((e) => (
              <BoardLine key={e.id} edge={e} board={board} titles={noteTitle} />
            ))}
          </svg>
          {topic.notes.map((n) => (
            <NoteCard
              key={n.id}
              note={n}
              selected={n.id === selected}
              style={{
                position: "absolute",
                left: board.positions[n.id]?.x,
                top: board.positions[n.id]?.y,
                width: CARD_W,
                minHeight: CARD_H,
              }}
              {...cardProps}
            />
          ))}
          {topic.sub_topics.map((s, i) => {
            const p = board.positions[`more-${i}`];
            return (
              <button
                key={s.id}
                type="button"
                onClick={() => onOpenTopic(s.id)}
                style={{
                  position: "absolute",
                  left: p?.x,
                  top: p?.y,
                  width: CARD_W,
                  minHeight: CARD_H / 1.5,
                }}
                className="border-border bg-muted/40 hover:bg-muted focus-visible:ring-ring/50 flex flex-col items-start justify-center gap-1 rounded-lg border border-dashed p-3 text-left text-sm focus-visible:ring-3 focus-visible:outline-none"
              >
                <span className="text-foreground font-medium">See more: {s.title}</span>
                <span className="text-muted-foreground inline-flex items-center gap-1 text-xs">
                  {s.note_count} notes <ArrowRight className="h-3 w-3" aria-hidden="true" />
                </span>
              </button>
            );
          })}
        </div>
      </div>

      {/* Narrow screens: a vertical list, with the relationship written between notes. */}
      <ol className="space-y-2 md:hidden">
        {readingOrder(topic.layout_type, topic.notes, topic.edges).map((n) => (
          <li key={n.id} className="space-y-1">
            <NoteCard note={n} selected={n.id === selected} {...cardProps} />
            {topic.edges
              .filter((e) => e.from_note_id === n.id)
              .map((e) => (
                <p
                  key={e.id}
                  className="text-muted-foreground flex items-center gap-1 pl-4 text-xs"
                >
                  <ArrowRight className="h-3 w-3" aria-hidden="true" />
                  {e.label}{" "}
                  <span className="text-foreground font-medium">{noteTitle.get(e.to_note_id)}</span>
                </p>
              ))}
          </li>
        ))}
        {topic.sub_topics.map((s) => (
          <li key={s.id}>
            <Button variant="outline" size="sm" onClick={() => onOpenTopic(s.id)}>
              See more: {s.title} ({s.note_count})
            </Button>
          </li>
        ))}
      </ol>

      {/* The lines, as text, for assistive technology on wide screens */}
      <ul className="sr-only" aria-label="Relationships between notes">
        {topic.edges.map((e) => (
          <li key={e.id}>
            {noteTitle.get(e.from_note_id)} {e.label} {noteTitle.get(e.to_note_id)}
          </li>
        ))}
      </ul>

      {current ? (
        <NotePanel
          note={current}
          subjectId={subjectId}
          showBody={mode === "read" || revealed.has(current.id)}
          onClose={() => setSelected(null)}
          onSaved={patchNote}
        />
      ) : null}
    </section>
  );
}

function BoardLine({
  edge,
  board,
  titles,
}: {
  edge: StudioEdge;
  board: ReturnType<typeof computeBoard>;
  titles: Map<string, string>;
}) {
  const a = board.positions[edge.from_note_id];
  const b = board.positions[edge.to_note_id];
  if (!a || !b) return null;
  const { a: p, b: q } = edgePoints(a, b);
  const contrast = edge.relation_type === "CONTRASTS_WITH";
  return (
    <g
      role="img"
      aria-label={`${titles.get(edge.from_note_id)} ${edge.label} ${titles.get(edge.to_note_id)}`}
    >
      <line
        x1={p.x}
        y1={p.y}
        x2={q.x}
        y2={q.y}
        className="stroke-muted-foreground"
        strokeWidth={1.5}
        strokeDasharray={contrast ? "6 4" : undefined}
        markerEnd={SYMMETRIC.has(edge.relation_type) ? undefined : "url(#studio-board-arrow)"}
      />
      <text
        x={(p.x + q.x) / 2}
        y={(p.y + q.y) / 2 - 4}
        textAnchor="middle"
        className="fill-muted-foreground stroke-card text-[10px]"
        strokeWidth={4}
        paintOrder="stroke"
      >
        {edge.label}
      </text>
    </g>
  );
}

function NoteCard({
  subjectId,
  note,
  selected,
  mode,
  revealed,
  saved,
  busy,
  style,
  onOpen,
  onReveal,
  onRecall,
}: {
  subjectId: string;
  note: StudioNote;
  selected: boolean;
  mode: StudioMode;
  revealed: Set<string>;
  saved: Set<string>;
  busy: string | null;
  style?: React.CSSProperties;
  onOpen: (id: string) => void;
  onReveal: (id: string) => void;
  onRecall: (note: StudioNote, result: RecallResult) => void;
}) {
  const meta = STATE_META[note.state];
  const hidden = mode === "recall" && !revealed.has(note.id);
  return (
    <div
      style={style}
      className={cn(
        "flex flex-col gap-1.5 rounded-lg border-2 p-3 shadow-sm",
        meta.card,
        selected && "ring-primary ring-2",
      )}
    >
      <button
        type="button"
        onClick={() => onOpen(note.id)}
        aria-label={`${note.title}, ${meta.label}. Open note details.`}
        className="focus-visible:ring-ring/50 rounded text-left focus-visible:ring-3 focus-visible:outline-none"
      >
        <span className="text-foreground block text-sm font-semibold">{note.title}</span>
        <span className="flex items-center gap-2">
          <StateTag state={note.state} />
          {note.is_new ? (
            <span className="bg-info/15 text-info rounded-full px-1.5 py-0.5 text-[10px] font-semibold">
              New
            </span>
          ) : null}
        </span>
      </button>
      {hidden ? (
        <Button
          variant="outline"
          size="sm"
          onClick={() => onReveal(note.id)}
          aria-label={`Tap to recall: ${note.title}`}
        >
          Tap to recall
        </Button>
      ) : (
        <p className="text-foreground text-sm">
          <FadedText subjectId={subjectId} noteId={note.id} body={note.body} />
        </p>
      )}
      {mode === "read" ? <NoteRewrite noteId={note.id} /> : null}
      {mode === "recall" && !hidden ? (
        <div className="flex items-center gap-1.5">
          <Button size="xs" disabled={busy === note.id} onClick={() => onRecall(note, "got_it")}>
            Got it
          </Button>
          <Button
            size="xs"
            variant="outline"
            disabled={busy === note.id}
            onClick={() => onRecall(note, "forgot")}
          >
            Forgot
          </Button>
          {saved.has(note.id) ? (
            <span role="status" className="text-success text-xs font-medium">
              Saved
            </span>
          ) : null}
        </div>
      ) : null}
    </div>
  );
}

function NotePanel({
  note,
  subjectId,
  showBody,
  onClose,
  onSaved,
}: {
  note: StudioNote;
  subjectId: string;
  showBody: boolean;
  onClose: () => void;
  onSaved: (note: StudioNote) => void;
}) {
  const [editing, setEditing] = useState(false);
  const [text, setText] = useState(note.body);
  const [problem, setProblem] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);
  const fieldId = useId();

  const save = async () => {
    setSaving(true);
    setProblem(null);
    try {
      onSaved(await studioApi.editNote(subjectId, note.id, text.trim()));
      setEditing(false);
    } catch {
      setProblem("Could not save your wording. Try again.");
    } finally {
      setSaving(false);
    }
  };

  return (
    <aside
      aria-label={`Details for ${note.title}`}
      className="border-border bg-card space-y-3 rounded-xl border p-4"
    >
      <div className="flex items-start justify-between gap-2">
        <div>
          <h4 className="text-foreground font-semibold">{note.title}</h4>
          <StateTag state={note.state} />
        </div>
        <Button variant="ghost" size="sm" onClick={onClose}>
          Close
        </Button>
      </div>

      {editing ? (
        <div className="space-y-2">
          <label htmlFor={fieldId} className="text-sm font-medium">
            Your one-line note
          </label>
          <textarea
            id={fieldId}
            value={text}
            maxLength={90}
            rows={2}
            onChange={(e) => setText(e.target.value)}
            className="border-border bg-background w-full rounded-lg border p-2 text-sm"
          />
          <p className="text-muted-foreground text-xs">{text.length}/90</p>
          {problem ? (
            <p role="alert" className="text-destructive text-sm">
              {problem}
            </p>
          ) : null}
          <div className="flex gap-2">
            <Button
              size="sm"
              disabled={saving || text.trim().length === 0}
              onClick={() => void save()}
            >
              Save
            </Button>
            <Button
              size="sm"
              variant="outline"
              onClick={() => {
                setEditing(false);
                setText(note.body);
              }}
            >
              Cancel
            </Button>
          </div>
        </div>
      ) : (
        <div className="space-y-2">
          <p className="text-foreground text-sm">
            {showBody ? note.body : "Hidden in Recall mode. Reveal the note on the board first."}
          </p>
          {showBody ? (
            <Button
              size="sm"
              variant="outline"
              onClick={() => {
                setText(note.body);
                setEditing(true);
              }}
            >
              <Pencil aria-hidden="true" /> Edit
            </Button>
          ) : null}
          {note.body_source === "user_edited" ? (
            <p className="text-muted-foreground text-xs">
              Your own wording. It is never overwritten.
            </p>
          ) : null}
        </div>
      )}

      {showBody && note.source_quote ? (
        <figure className="border-border border-l-2 pl-3">
          <blockquote className="text-muted-foreground text-sm italic">
            “{note.source_quote}”
          </blockquote>
          <figcaption className="text-muted-foreground mt-1 text-xs">
            {note.source ? (
              <>
                {note.source.document_name}
                {note.source.page_number ? `, page ${note.source.page_number}` : ""}
                {note.source.slide_number ? `, slide ${note.source.slide_number}` : ""}
                {" · "}
                <Link
                  className="text-primary underline underline-offset-2"
                  href={`/documents/${note.source.document_id}${query({
                    page: note.source.page_number ?? note.source.slide_number ?? undefined,
                    chunk: note.source_chunk_id ?? undefined,
                  })}`}
                >
                  Open document
                </Link>
              </>
            ) : (
              "Source passage"
            )}
          </figcaption>
        </figure>
      ) : null}
    </aside>
  );
}
