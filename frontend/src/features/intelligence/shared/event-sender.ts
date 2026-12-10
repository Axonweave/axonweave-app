import { usageSignalsApi, type UsageEvent } from "@/lib/api/intelligence/usage-signals";
import { localProfileApi } from "@/lib/api/intelligence/trust";
import { countLocally, syncLocalProfile } from "./local-profile-store";
import { loadFlags } from "./use-flags";

const FLUSH_MS = 8000;
const MAX_QUEUE = 20;
const GATE_MS = 60_000;

interface Gate {
  open: boolean;
  offKinds: Set<string>;
  local: boolean; // local-first: count on this device instead of sending
  at: number;
}

const queue: UsageEvent[] = [];
let timer: ReturnType<typeof setTimeout> | null = null;
let gate: Gate | null = null;

/** Whether events may be sent at all: the flag is on, the learner allowed tracking, and which event
 *  kinds belong to signals they switched off. Cached for a minute. */
async function currentGate(): Promise<Gate> {
  if (gate && Date.now() - gate.at < GATE_MS) return gate;
  const closed: Gate = { open: false, offKinds: new Set(), local: false, at: Date.now() };
  try {
    const flags = await loadFlags();
    if (!flags.has("usage_signals.events")) return (gate = closed);
    const list = await usageSignalsApi.signals();
    const off = new Set<string>();
    for (const s of list.signals) if (!s.on) s.kinds.forEach((k) => off.add(k));
    let local = false;
    if (flags.has("trust.local_profile")) {
      local = await localProfileApi
        .get()
        .then((p) => p.enabled)
        .catch(() => false);
    }
    return (gate = { open: list.tracking_enabled, offKinds: off, local, at: Date.now() });
  } catch {
    return (gate = closed);
  }
}

/** Forget what was learned about consent (call after the learner changes a switch). */
export function resetGate(): void {
  gate = null;
}

/** Send what is waiting. Never throws: recording must not break the screen. */
export async function flush(keepalive = false): Promise<void> {
  if (timer) clearTimeout(timer);
  timer = null;
  const batch = queue.splice(0, MAX_QUEUE * 2);
  if (batch.length === 0) return;
  try {
    const g = await currentGate();
    const allowed = g.open ? batch.filter((e) => !g.offKinds.has(e.kind)) : [];
    if (g.local) {
      // local-first: the marks stay here; only a daily count is sent
      countLocally(allowed.length);
      await syncLocalProfile();
    } else if (allowed.length > 0) {
      await usageSignalsApi.send(allowed, keepalive);
    }
  } catch {
    // dropped on purpose: usage marks are never worth interrupting the learner
  }
}

/** Queue one usage mark. Batched, and only sent when the gate is open. Never put text in `meta`. */
export function track(event: UsageEvent): void {
  queue.push(event);
  if (queue.length >= MAX_QUEUE) void flush();
  else if (!timer) timer = setTimeout(() => void flush(), FLUSH_MS);
}
