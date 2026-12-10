"use client";

import { useCallback, useEffect, useState } from "react";
import { Button } from "@/components/ui/button";
import { mapsApi, type SharedMapLink, type SharedMapSnapshot } from "@/lib/api/intelligence/social";
import { RELATIONSHIP_LABELS } from "@/lib/api/knowledge";
import { useFlags } from "../shared/use-flags";
import { useSubjectChoices } from "./use-subject-choices";

function Snapshot({ map }: { map: SharedMapSnapshot }) {
  const title = (no: number) => map.notes.find((n) => n.no === no)?.title ?? "";
  return (
    <div className="space-y-3 text-sm">
      <h3 className="text-base font-semibold">{map.name}</h3>
      <p className="text-muted-foreground text-xs">
        A read-only copy. {map.includes_notes ? "It includes note text." : "Titles and links only."}{" "}
        Available until {new Date(map.expires_at).toLocaleDateString()}.
      </p>
      {map.topics.map((t) => (
        <section key={t.no} className="space-y-1">
          <h4 className="font-medium">{t.title}</h4>
          <ul className="list-disc pl-5">
            {map.notes
              .filter((n) => n.topic === t.no)
              .map((n) => (
                <li key={n.no}>
                  {n.title}
                  {n.body ? (
                    <span className="text-muted-foreground block text-xs">{n.body}</span>
                  ) : null}
                </li>
              ))}
          </ul>
        </section>
      ))}
      {map.links.length > 0 ? (
        <section className="space-y-1">
          <h4 className="font-medium">Links</h4>
          <ul className="list-disc pl-5">
            {map.links.map((l) => (
              <li key={`${l.from}-${l.to}-${l.relation}`}>
                {title(l.from)}{" "}
                <span className="text-muted-foreground">
                  {RELATIONSHIP_LABELS[l.relation] ?? l.relation}
                </span>{" "}
                {title(l.to)}
              </li>
            ))}
          </ul>
        </section>
      ) : null}
    </div>
  );
}

/** Share a read-only copy of a revision map by link, or open one you were sent. */
export function SharedMaps({ initialToken }: { initialToken?: string }) {
  const { isOn } = useFlags();
  const on = isOn("social.shared_maps");
  const subjects = useSubjectChoices(on);
  const [mine, setMine] = useState<SharedMapLink[] | null>(null);
  const [subject, setSubject] = useState("");
  const [withNotes, setWithNotes] = useState(false);
  const [link, setLink] = useState<string | null>(null);
  const [token, setToken] = useState(initialToken ?? "");
  const [view, setView] = useState<SharedMapSnapshot | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(() => {
    mapsApi
      .list()
      .then(setMine)
      .catch(() => setError("Could not load your links."));
  }, []);

  useEffect(() => {
    if (on) load();
  }, [on, load]);

  if (!on) return <p className="text-muted-foreground text-sm">Map sharing is not switched on.</p>;

  async function share() {
    setError(null);
    try {
      const m = await mapsApi.create(subject, withNotes, 7);
      setLink(`${window.location.origin}/shared-maps?token=${encodeURIComponent(m.token ?? "")}`);
      load();
    } catch {
      setError("Could not share it. The subject needs a built revision map first.");
    }
  }

  async function open(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    try {
      setView(await mapsApi.view(token.trim()));
    } catch {
      setError("That map was not found. The link may have expired or been withdrawn.");
    }
  }

  return (
    <div className="space-y-6">
      {error ? <p className="text-destructive text-sm">{error}</p> : null}
      <section className="space-y-2">
        <h2 className="text-lg font-semibold">Share a map</h2>
        <p className="text-muted-foreground text-sm">
          A read-only copy of titles and links. It is a snapshot: later changes are not shown. The
          link works for 7 days and you can withdraw it at any time.
        </p>
        <div className="flex flex-wrap items-center gap-2 text-sm">
          <select
            aria-label="Subject"
            className="border-input bg-background rounded-md border px-2 py-1"
            value={subject}
            onChange={(e) => setSubject(e.target.value)}
          >
            <option value="">Choose a subject…</option>
            {subjects.map((s) => (
              <option key={s.id} value={s.id}>
                {s.name}
              </option>
            ))}
          </select>
          <label className="flex items-center gap-2">
            <input
              type="checkbox"
              checked={withNotes}
              onChange={(e) => setWithNotes(e.target.checked)}
            />
            Include my note text
          </label>
          <Button size="sm" disabled={!subject} onClick={() => void share()}>
            Share this map
          </Button>
        </div>
        {link ? (
          <div className="space-y-1 rounded-lg border p-3 text-sm">
            <p className="font-medium">Link to send (shown only now)</p>
            <code className="block text-xs break-all">{link}</code>
          </div>
        ) : null}
        <ul className="space-y-2 text-sm">
          {(mine ?? []).map((m) => (
            <li
              key={m.id}
              className="flex flex-wrap items-center justify-between gap-2 rounded-lg border p-2"
            >
              <span>
                {m.name} · {m.includes_notes ? "with notes" : "titles and links"} · until{" "}
                {new Date(m.expires_at).toLocaleDateString()}
              </span>
              <Button
                size="sm"
                variant="outline"
                onClick={() =>
                  void mapsApi
                    .revoke(m.id)
                    .then(setMine)
                    .catch(() => setError("Could not withdraw it."))
                }
              >
                Withdraw
              </Button>
            </li>
          ))}
        </ul>
      </section>
      <section className="space-y-2">
        <h2 className="text-lg font-semibold">Open a shared map</h2>
        <form onSubmit={(e) => void open(e)} className="flex flex-wrap items-end gap-2 text-sm">
          <label className="flex flex-col gap-1">
            Code from a friend
            <input
              className="border-input bg-background rounded-md border px-2 py-1"
              value={token}
              onChange={(e) => setToken(e.target.value)}
            />
          </label>
          <Button size="sm" type="submit" disabled={token.trim().length < 10}>
            Open
          </Button>
        </form>
        {view ? <Snapshot map={view} /> : null}
      </section>
    </div>
  );
}
