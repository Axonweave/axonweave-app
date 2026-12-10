import { localProfileApi } from "@/lib/api/intelligence/trust";

const KEY = "aw.localProfile.v1";
const KEEP_DAYS = 60;

interface Store {
  days: Record<string, number>; // YYYY-MM-DD (UTC) -> study marks seen on this device
  sent: Record<string, number>; // what the server already has for each day
}

function read(): Store {
  try {
    const raw = window.localStorage.getItem(KEY);
    if (raw) {
      const s = JSON.parse(raw) as Partial<Store>;
      return { days: s.days ?? {}, sent: s.sent ?? {} };
    }
  } catch {
    // unreadable storage: start empty
  }
  return { days: {}, sent: {} };
}

function write(s: Store): void {
  try {
    const keep = Object.keys(s.days).sort().slice(-KEEP_DAYS);
    const days: Record<string, number> = {};
    const sent: Record<string, number> = {};
    for (const d of keep) {
      days[d] = s.days[d] ?? 0;
      if (d in s.sent) sent[d] = s.sent[d] ?? 0;
    }
    window.localStorage.setItem(KEY, JSON.stringify({ days, sent }));
  } catch {
    // storage full or blocked: the profile just stays smaller
  }
}

/** Count study marks on this device. The marks themselves are never kept or sent. */
export function countLocally(n: number): void {
  if (typeof window === "undefined" || n <= 0) return;
  const s = read();
  const day = new Date().toISOString().slice(0, 10);
  s.days[day] = (s.days[day] ?? 0) + n;
  write(s);
}

/** Send only the days whose count changed: a date and a number each. */
export async function syncLocalProfile(): Promise<void> {
  if (typeof window === "undefined") return;
  const s = read();
  const changed = Object.entries(s.days)
    .filter(([d, n]) => s.sent[d] !== n)
    .map(([day, events]) => ({ day, events: Math.min(events, 5000) }));
  if (changed.length === 0) return;
  try {
    await localProfileApi.sendDays(changed.slice(-60));
    for (const c of changed) s.sent[c.day] = s.days[c.day] ?? c.events;
    write(s);
  } catch {
    // try again at the next flush
  }
}

/** Forget everything kept on this device. */
export function clearLocalProfile(): void {
  try {
    window.localStorage.removeItem(KEY);
  } catch {
    // nothing to clear
  }
}
