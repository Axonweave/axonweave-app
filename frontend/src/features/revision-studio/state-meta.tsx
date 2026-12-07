import { CircleCheck, CircleHelp, CircleX, TriangleAlert, type LucideIcon } from "lucide-react";
import type { StudioMastery, StudioState } from "@/lib/api/revision-studio";
import { cn } from "@/lib/utils";

/**
 * One meaning per colour, everywhere in the studio: green remembered, amber shaky, red forgotten,
 * grey not tested. Colour is never the only signal: every state also has an icon and a word.
 */
export const STATE_META: Record<
  StudioState,
  { label: string; icon: LucideIcon; card: string; tag: string; bar: string }
> = {
  remembered: {
    label: "Remembered",
    icon: CircleCheck,
    card: "border-success/60 bg-success/10",
    tag: "text-success",
    bar: "bg-success",
  },
  shaky: {
    label: "Shaky",
    icon: TriangleAlert,
    card: "border-warning/60 bg-warning/10",
    tag: "text-warning",
    bar: "bg-warning",
  },
  forgotten: {
    label: "Forgotten",
    icon: CircleX,
    card: "border-destructive/60 bg-destructive/10",
    tag: "text-destructive",
    bar: "bg-destructive",
  },
  not_tested: {
    label: "Not tested",
    icon: CircleHelp,
    card: "border-border bg-muted/50",
    tag: "text-muted-foreground",
    bar: "bg-muted-foreground",
  },
};

export const STATE_ORDER: StudioState[] = ["remembered", "shaky", "forgotten", "not_tested"];

export function StateTag({ state, className }: { state: StudioState; className?: string }) {
  const meta = STATE_META[state];
  const Icon = meta.icon;
  return (
    <span className={cn("inline-flex items-center gap-1 text-xs font-medium", meta.tag, className)}>
      <Icon className="h-3.5 w-3.5" aria-hidden="true" />
      {meta.label}
    </span>
  );
}

/** Stacked bar of the four states with a text summary for screen readers. */
export function MasteryStrip({ mastery }: { mastery: StudioMastery }) {
  const total = STATE_ORDER.reduce((n, s) => n + (mastery.counts[s] ?? 0), 0);
  const summary = STATE_ORDER.map(
    (s) => `${mastery.counts[s] ?? 0} ${STATE_META[s].label.toLowerCase()}`,
  ).join(", ");
  return (
    <div
      role="img"
      aria-label={summary}
      className="bg-muted flex h-1.5 w-full overflow-hidden rounded-full"
    >
      {total > 0
        ? STATE_ORDER.map((s) =>
            (mastery.counts[s] ?? 0) > 0 ? (
              <span
                key={s}
                className={STATE_META[s].bar}
                style={{ width: `${((mastery.counts[s] ?? 0) / total) * 100}%` }}
              />
            ) : null,
          )
        : null}
    </div>
  );
}

/** How badly a topic needs revising: forgotten counts double. Used to order "weakest first". */
export function need(mastery: StudioMastery): number {
  return (mastery.counts.forgotten ?? 0) * 2 + (mastery.counts.shaky ?? 0);
}
