/**
 * Positions for a topic board, computed from the layout type and the note order only. Nothing is
 * stored: the same notes and links always give the same picture, and the learner's layout override
 * simply changes `layout`.
 */
import type { StudioEdge, StudioLayout, StudioNote } from "@/lib/api/revision-studio";

export const CARD_W = 196;
export const CARD_H = 104;
const GAP_X = 56;
const GAP_Y = 64;
const PAD = 24;

export interface Point {
  x: number;
  y: number;
}
export interface BoardLayout {
  positions: Record<string, Point>;
  width: number;
  height: number;
}

const HIERARCHY = new Set(["IS_A", "PART_OF", "EXAMPLE_OF"]);

function grid(ids: string[], cols: number, startY = PAD): Record<string, Point> {
  const out: Record<string, Point> = {};
  ids.forEach((id, i) => {
    out[id] = {
      x: PAD + (i % cols) * (CARD_W + GAP_X),
      y: startY + Math.floor(i / cols) * (CARD_H + GAP_Y),
    };
  });
  return out;
}

function around(ids: string[], center: Point, radius: number, offset = -Math.PI / 2) {
  const out: Record<string, Point> = {};
  ids.forEach((id, i) => {
    const a = offset + (2 * Math.PI * i) / Math.max(ids.length, 1);
    out[id] = {
      x: center.x + radius * Math.cos(a) - CARD_W / 2,
      y: center.y + radius * Math.sin(a) - CARD_H / 2,
    };
  });
  return out;
}

function bounds(positions: Record<string, Point>): { width: number; height: number } {
  const pts = Object.values(positions);
  return {
    width: Math.max(...pts.map((p) => p.x + CARD_W), CARD_W) + PAD,
    height: Math.max(...pts.map((p) => p.y + CARD_H), CARD_H) + PAD,
  };
}

/** Learning order: earlier first. `A needed for B` puts A first; `A depends on B` puts B first. */
export function flowOrder(ids: string[], edges: StudioEdge[]): string[] {
  const out = new Map<string, string[]>(ids.map((i) => [i, []]));
  const indeg = new Map<string, number>(ids.map((i) => [i, 0]));
  for (const e of edges) {
    let a: string | null = null;
    let b: string | null = null;
    if (e.relation_type === "PREREQUISITE_OF") [a, b] = [e.from_note_id, e.to_note_id];
    else if (e.relation_type === "DEPENDS_ON") [a, b] = [e.to_note_id, e.from_note_id];
    if (a && b && out.has(a) && out.has(b) && a !== b) {
      out.get(a)!.push(b);
      indeg.set(b, (indeg.get(b) ?? 0) + 1);
    }
  }
  const order: string[] = [];
  const ready = ids.filter((i) => (indeg.get(i) ?? 0) === 0);
  while (ready.length) {
    const n = ready.shift()!;
    order.push(n);
    for (const m of out.get(n) ?? []) {
      indeg.set(m, (indeg.get(m) ?? 1) - 1);
      if (indeg.get(m) === 0) ready.push(m);
    }
  }
  for (const i of ids) if (!order.includes(i)) order.push(i); // anything left keeps note order
  return order;
}

function treeLayout(ids: string[], edges: StudioEdge[]): Record<string, Point> {
  const parent = new Map<string, string>();
  for (const e of edges) {
    if (HIERARCHY.has(e.relation_type) && !parent.has(e.from_note_id)) {
      parent.set(e.from_note_id, e.to_note_id);
    }
  }
  const depth = (id: string): number => {
    let d = 0;
    let cur = id;
    const seen = new Set<string>();
    while (parent.has(cur) && !seen.has(cur)) {
      seen.add(cur);
      cur = parent.get(cur)!;
      d += 1;
    }
    return d;
  };
  const rows = new Map<number, string[]>();
  for (const id of ids) {
    const d = depth(id);
    rows.set(d, [...(rows.get(d) ?? []), id]);
  }
  const widest = Math.max(...[...rows.values()].map((r) => r.length), 1);
  const total = widest * CARD_W + (widest - 1) * GAP_X;
  const out: Record<string, Point> = {};
  [...rows.keys()]
    .sort((a, b) => a - b)
    .forEach((d, level) => {
      const row = rows.get(d)!;
      const rowW = row.length * CARD_W + (row.length - 1) * GAP_X;
      row.forEach((id, i) => {
        out[id] = {
          x: PAD + (total - rowW) / 2 + i * (CARD_W + GAP_X),
          y: PAD + level * (CARD_H + GAP_Y),
        };
      });
    });
  return out;
}

function contrastLayout(ids: string[], edges: StudioEdge[]): Record<string, Point> {
  const pair = edges.find((e) => e.relation_type === "CONTRASTS_WITH");
  if (!pair) return grid(ids, 2);
  const [a, b] = [pair.from_note_id, pair.to_note_id];
  const near = (head: string, other: string) =>
    ids.filter(
      (id) =>
        id !== head &&
        id !== other &&
        edges.some(
          (e) =>
            (e.from_note_id === head && e.to_note_id === id) ||
            (e.to_note_id === head && e.from_note_id === id),
        ),
    );
  const left = [a, ...near(a, b)];
  const right = [b, ...near(b, a).filter((id) => !left.includes(id))];
  const shared = ids.filter((id) => !left.includes(id) && !right.includes(id));
  const colX = [PAD, PAD + CARD_W + GAP_X * 3];
  const out: Record<string, Point> = {};
  left.forEach((id, i) => (out[id] = { x: colX[0], y: PAD + i * (CARD_H + GAP_Y) }));
  right.forEach((id, i) => (out[id] = { x: colX[1], y: PAD + i * (CARD_H + GAP_Y) }));
  const rows = Math.max(left.length, right.length);
  const sharedStart = PAD + rows * (CARD_H + GAP_Y);
  const sharedW = shared.length * CARD_W + Math.max(shared.length - 1, 0) * GAP_X;
  const mid = (colX[1] + CARD_W - colX[0]) / 2 + colX[0] - sharedW / 2;
  shared.forEach(
    (id, i) => (out[id] = { x: Math.max(PAD, mid) + i * (CARD_W + GAP_X), y: sharedStart }),
  );
  return out;
}

export function computeBoard(
  layout: StudioLayout,
  notes: StudioNote[],
  edges: StudioEdge[],
  extraSlots = 0,
): BoardLayout {
  const ids = notes.map((n) => n.id);
  let positions: Record<string, Point>;
  switch (layout) {
    case "cycle": {
      const r = Math.max(150, ids.length * 42);
      positions = around(ids, { x: r + CARD_W / 2 + PAD, y: r + CARD_H / 2 + PAD }, r);
      break;
    }
    case "web": {
      const degree = new Map<string, number>(ids.map((i) => [i, 0]));
      for (const e of edges) {
        degree.set(e.from_note_id, (degree.get(e.from_note_id) ?? 0) + 1);
        degree.set(e.to_note_id, (degree.get(e.to_note_id) ?? 0) + 1);
      }
      const hub = [...ids].sort((a, b) => (degree.get(b) ?? 0) - (degree.get(a) ?? 0))[0];
      const rest = ids.filter((i) => i !== hub);
      const r = Math.max(210, rest.length * 40);
      const c = { x: r + CARD_W / 2 + PAD, y: r + CARD_H / 2 + PAD };
      positions = {
        ...(hub ? { [hub]: { x: c.x - CARD_W / 2, y: c.y - CARD_H / 2 } } : {}),
        ...around(rest, c, r),
      };
      break;
    }
    case "tree":
      positions = treeLayout(ids, edges);
      break;
    case "flow":
      positions = grid(flowOrder(ids, edges), 3);
      break;
    case "contrast":
      positions = contrastLayout(ids, edges);
      break;
    default:
      positions = grid(ids, Math.max(2, Math.ceil(Math.sqrt(ids.length || 1))));
  }
  const base = bounds(positions);
  // "see more" notes for sub-topics sit in a row under the board
  const extra: Record<string, Point> = {};
  for (let i = 0; i < extraSlots; i++) {
    extra[`more-${i}`] = {
      x: PAD + (i % 3) * (CARD_W + GAP_X),
      y: base.height + Math.floor(i / 3) * (CARD_H + GAP_Y) - PAD / 2,
    };
  }
  const all = { ...positions, ...extra };
  return { positions: all, ...bounds(all) };
}

/** Where a line leaves one card and enters the next: the points on the card borders. */
export function edgePoints(from: Point, to: Point): { a: Point; b: Point } {
  const fc = { x: from.x + CARD_W / 2, y: from.y + CARD_H / 2 };
  const tc = { x: to.x + CARD_W / 2, y: to.y + CARD_H / 2 };
  const clip = (c: Point, d: Point) => {
    const dx = d.x - c.x;
    const dy = d.y - c.y;
    const sx = dx === 0 ? Infinity : CARD_W / 2 / Math.abs(dx);
    const sy = dy === 0 ? Infinity : CARD_H / 2 / Math.abs(dy);
    const s = Math.min(sx, sy);
    return { x: c.x + dx * s, y: c.y + dy * s };
  };
  return { a: clip(fc, tc), b: clip(tc, fc) };
}

/** Notes in reading order for the narrow-screen list: the layout's own order. */
export function readingOrder(
  layout: StudioLayout,
  notes: StudioNote[],
  edges: StudioEdge[],
): StudioNote[] {
  const ids =
    layout === "flow"
      ? flowOrder(
          notes.map((n) => n.id),
          edges,
        )
      : notes.map((n) => n.id);
  const byId = new Map(notes.map((n) => [n.id, n]));
  return ids.map((i) => byId.get(i)!).filter(Boolean);
}
