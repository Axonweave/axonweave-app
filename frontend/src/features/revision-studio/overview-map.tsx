"use client";

import { Layers } from "lucide-react";
import type { StudioOverview } from "@/lib/api/revision-studio";
import { LAYOUT_LABELS } from "@/lib/api/revision-studio";
import { cn } from "@/lib/utils";
import { MasteryStrip, StateTag, need } from "./state-meta";

const BOX_W = 208;
const BOX_H = 112;
const GAP_X = 72;
const GAP_Y = 64;
const PAD = 16;

/** Topic boxes joined by arrows (one arrow per pair of topics, labelled with the link count). */
export function OverviewMap({
  overview,
  selectedId,
  onOpen,
}: {
  overview: StudioOverview;
  selectedId: string | null;
  onOpen: (topicId: string) => void;
}) {
  const topics = overview.topics;
  const cols = Math.min(4, Math.max(1, Math.ceil(Math.sqrt(topics.length))));
  const pos = new Map(
    topics.map((t, i) => [
      t.id,
      { x: PAD + (i % cols) * (BOX_W + GAP_X), y: PAD + Math.floor(i / cols) * (BOX_H + GAP_Y) },
    ]),
  );
  const rows = Math.ceil(topics.length / cols);
  const width = PAD * 2 + cols * BOX_W + (cols - 1) * GAP_X;
  const height = PAD * 2 + rows * BOX_H + (rows - 1) * GAP_Y;
  const title = new Map(topics.map((t) => [t.id, t.title]));

  const lines = overview.links.flatMap((l) => {
    const a = pos.get(l.from_topic_id);
    const b = pos.get(l.to_topic_id);
    if (!a || !b) return [];
    const ac = { x: a.x + BOX_W / 2, y: a.y + BOX_H / 2 };
    const bc = { x: b.x + BOX_W / 2, y: b.y + BOX_H / 2 };
    const clip = (c: { x: number; y: number }, d: { x: number; y: number }) => {
      const dx = d.x - c.x;
      const dy = d.y - c.y;
      const s = Math.min(
        dx === 0 ? Infinity : BOX_W / 2 / Math.abs(dx),
        dy === 0 ? Infinity : BOX_H / 2 / Math.abs(dy),
      );
      return { x: c.x + dx * s, y: c.y + dy * s };
    };
    return [{ ...l, p: clip(ac, bc), q: clip(bc, ac) }];
  });

  return (
    <div>
      {/* Wide screens: a map. Small screens: the same topics as a list. */}
      <div className="border-border bg-card hidden overflow-auto rounded-xl border md:block">
        <div className="relative" style={{ width, height }}>
          <svg width={width} height={height} className="absolute inset-0" aria-hidden="true">
            <defs>
              <marker
                id="studio-arrow"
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
            {lines.map((l) => (
              <g key={`${l.from_topic_id}-${l.to_topic_id}`}>
                <line
                  x1={l.p.x}
                  y1={l.p.y}
                  x2={l.q.x}
                  y2={l.q.y}
                  className="stroke-muted-foreground"
                  strokeWidth={1.5}
                  markerEnd="url(#studio-arrow)"
                />
                <text
                  x={(l.p.x + l.q.x) / 2}
                  y={(l.p.y + l.q.y) / 2 - 4}
                  textAnchor="middle"
                  className="fill-muted-foreground text-[10px]"
                >
                  {l.count} {l.count === 1 ? "link" : "links"}
                </text>
              </g>
            ))}
          </svg>
          {topics.map((t) => {
            const p = pos.get(t.id)!;
            return (
              <TopicBox
                key={t.id}
                topic={t}
                selected={t.id === selectedId}
                onOpen={onOpen}
                style={{ left: p.x, top: p.y, width: BOX_W, height: BOX_H, position: "absolute" }}
              />
            );
          })}
        </div>
      </div>

      <ul className="space-y-2 md:hidden">
        {topics.map((t) => (
          <li key={t.id}>
            <TopicBox topic={t} selected={t.id === selectedId} onOpen={onOpen} />
          </li>
        ))}
      </ul>

      {/* The arrows, as text, for assistive technology */}
      {overview.links.length > 0 ? (
        <ul className="sr-only" aria-label="Links between topics">
          {overview.links.map((l) => (
            <li key={`${l.from_topic_id}-${l.to_topic_id}`}>
              {title.get(l.from_topic_id)} connects to {title.get(l.to_topic_id)} through {l.count}{" "}
              {l.count === 1 ? "link" : "links"}
            </li>
          ))}
        </ul>
      ) : null}
    </div>
  );
}

function TopicBox({
  topic,
  selected,
  onOpen,
  style,
}: {
  topic: StudioOverview["topics"][number];
  selected: boolean;
  onOpen: (id: string) => void;
  style?: React.CSSProperties;
}) {
  const m = topic.mastery;
  const worst =
    (m.counts.forgotten ?? 0) > 0
      ? "forgotten"
      : (m.counts.shaky ?? 0) > 0
        ? "shaky"
        : (m.counts.remembered ?? 0) > 0
          ? "remembered"
          : "not_tested";
  const edge = {
    forgotten: "border-destructive/60",
    shaky: "border-warning/60",
    remembered: "border-success/60",
    not_tested: "border-border",
  }[worst];
  return (
    <button
      type="button"
      onClick={() => onOpen(topic.id)}
      style={style}
      aria-pressed={selected}
      aria-label={`${topic.title}: ${topic.note_count} notes, ${m.needs_review} need review. Open topic.`}
      className={cn(
        "bg-card hover:bg-muted/60 focus-visible:ring-ring/50 flex w-full flex-col justify-between rounded-xl border-2 p-3 text-left transition-colors focus-visible:ring-3 focus-visible:outline-none",
        edge,
        selected && "ring-primary ring-2",
      )}
    >
      <span>
        <span className="text-foreground line-clamp-2 text-sm font-semibold">{topic.title}</span>
        <span className="text-muted-foreground mt-0.5 flex items-center gap-1 text-xs">
          <Layers className="h-3 w-3" aria-hidden="true" />
          {topic.note_count} notes · {LAYOUT_LABELS[topic.layout_type].split(" ")[0]}
        </span>
      </span>
      <span className="space-y-1">
        <MasteryStrip mastery={m} />
        <span className="flex items-center justify-between gap-2">
          {m.needs_review > 0 ? (
            <StateTag state={(m.counts.forgotten ?? 0) > 0 ? "forgotten" : "shaky"} />
          ) : (m.counts.remembered ?? 0) > 0 ? (
            <StateTag state="remembered" />
          ) : (
            <StateTag state="not_tested" />
          )}
          {need(m) > 0 ? (
            <span className="text-muted-foreground text-xs">{m.needs_review} to review</span>
          ) : null}
        </span>
      </span>
    </button>
  );
}
