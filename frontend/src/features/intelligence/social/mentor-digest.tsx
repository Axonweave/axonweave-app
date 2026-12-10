"use client";

import { useCallback, useEffect, useState } from "react";
import { Button } from "@/components/ui/button";
import { digestApi, type MentorDigestView, type MentorLink } from "@/lib/api/intelligence/social";
import { useFlags } from "../shared/use-flags";

const STATUS: Record<string, string> = {
  open: "still open",
  tried: "tried, not yet right",
  cleared: "cleared",
};

/** Share this week's doubts with a mentor: only the conversation titles and a status, never the
 *  text. You start it, it expires, and you can withdraw it. */
export function MentorDigest({ initialToken }: { initialToken?: string }) {
  const { isOn } = useFlags();
  const on = isOn("social.mentor_digest");
  const [mine, setMine] = useState<MentorLink[] | null>(null);
  const [link, setLink] = useState<string | null>(null);
  const [token, setToken] = useState(initialToken ?? "");
  const [view, setView] = useState<MentorDigestView | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(() => {
    digestApi
      .list()
      .then(setMine)
      .catch(() => setError("Could not load your links."));
  }, []);

  useEffect(() => {
    if (on) load();
  }, [on, load]);

  if (!on)
    return <p className="text-muted-foreground text-sm">Sharing doubts is not switched on.</p>;

  async function share() {
    setError(null);
    try {
      const d = await digestApi.create();
      setLink(`${window.location.origin}/mentor?token=${encodeURIComponent(d.token ?? "")}`);
      load();
    } catch {
      setError("Could not make a link.");
    }
  }

  async function open(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    try {
      setView(await digestApi.view(token.trim()));
    } catch {
      setError("That list was not found. The link may have expired or been withdrawn.");
    }
  }

  return (
    <div className="space-y-6">
      {error ? <p className="text-destructive text-sm">{error}</p> : null}
      <section className="space-y-2">
        <h2 className="text-lg font-semibold">Share my open doubts</h2>
        <p className="text-muted-foreground text-sm">
          This makes a list of this week&apos;s doubts by conversation title and status. The text of
          your doubts and of the answers is not shared. The link works for 7 days.
        </p>
        <Button size="sm" onClick={() => void share()}>
          Share my open doubts
        </Button>
        {link ? (
          <div className="space-y-1 rounded-lg border p-3 text-sm">
            <p className="font-medium">Link to send (shown only now)</p>
            <code className="block text-xs break-all">{link}</code>
          </div>
        ) : null}
        <ul className="space-y-2 text-sm">
          {(mine ?? []).map((d) => (
            <li
              key={d.id}
              className="flex flex-wrap items-center justify-between gap-2 rounded-lg border p-2"
            >
              <span>
                {d.open} open when shared · until {new Date(d.expires_at).toLocaleDateString()}
              </span>
              <Button
                size="sm"
                variant="outline"
                onClick={() =>
                  void digestApi
                    .revoke(d.id)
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
        <h2 className="text-lg font-semibold">Open a list sent to you</h2>
        <form onSubmit={(e) => void open(e)} className="flex flex-wrap items-end gap-2 text-sm">
          <label className="flex flex-col gap-1">
            Code from a learner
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
        {view ? (
          <div className="space-y-1 text-sm">
            <p className="font-medium">
              {view.open} still open. Available until{" "}
              {new Date(view.expires_at).toLocaleDateString()}.
            </p>
            <ul className="list-disc pl-5">
              {view.items.map((i) => (
                <li key={`${i.title}-${i.status}`}>
                  {i.title} · {STATUS[i.status] ?? i.status}
                  {i.doubts > 1 ? ` (${i.doubts} doubts)` : ""}
                </li>
              ))}
            </ul>
          </div>
        ) : null}
      </section>
    </div>
  );
}
