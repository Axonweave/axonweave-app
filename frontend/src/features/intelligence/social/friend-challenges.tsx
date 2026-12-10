"use client";

import { useCallback, useEffect, useState } from "react";
import { Button } from "@/components/ui/button";
import {
  challengesApi,
  type Challenge,
  type ChallengeAnswer,
  type OpenChallenge,
} from "@/lib/api/intelligence/social";
import { subjectsApi } from "@/lib/api/subjects";
import { workspacesApi } from "@/lib/api/workspaces";
import { useFlags } from "../shared/use-flags";

interface SubjectChoice {
  id: string;
  name: string;
}

function Take({ open }: { open: OpenChallenge }) {
  const [picked, setPicked] = useState<(string | null)[]>(open.questions.map(() => null));
  const [result, setResult] = useState<ChallengeAnswer | null>(null);
  const [error, setError] = useState(false);

  if (open.already_answered && open.result) {
    return (
      <p className="text-sm">
        You already answered this one: {open.result.correct} of {open.result.total}.
      </p>
    );
  }
  if (result) {
    return (
      <div className="space-y-1 text-sm">
        <p className="font-medium">
          You got {result.correct} of {result.total}.
        </p>
        <ol className="list-decimal pl-5">
          {open.questions.map((q, i) => (
            <li key={q.text}>
              {q.text} Right answer: {q.options.find((o) => o.id === result.key[i])?.text}
            </li>
          ))}
        </ol>
      </div>
    );
  }
  return (
    <form
      className="space-y-3 text-sm"
      onSubmit={(e) => {
        e.preventDefault();
        setError(false);
        challengesApi
          .answer(open.id, picked)
          .then(setResult)
          .catch(() => setError(true));
      }}
    >
      {open.questions.map((q, i) => (
        <fieldset key={q.text} className="space-y-1">
          <legend className="font-medium">
            {i + 1}. {q.text}
          </legend>
          {q.options.map((o) => (
            <label key={o.id} className="flex items-center gap-2">
              <input
                type="radio"
                name={`q${i}`}
                checked={picked[i] === o.id}
                onChange={() => setPicked((p) => p.map((x, j) => (j === i ? o.id : x)))}
              />
              {o.text}
            </label>
          ))}
        </fieldset>
      ))}
      {error ? <p className="text-destructive">That did not work.</p> : null}
      <Button size="sm" type="submit" disabled={picked.some((p) => p === null)}>
        Check my answers
      </Button>
    </form>
  );
}

/** Friend challenge: send three questions from a subject by link, or answer one you were sent. */
export function FriendChallenges({ initialToken }: { initialToken?: string }) {
  const { isOn } = useFlags();
  const on = isOn("social.challenges");
  const [mine, setMine] = useState<Challenge[] | null>(null);
  const [subjects, setSubjects] = useState<SubjectChoice[]>([]);
  const [subject, setSubject] = useState("");
  const [link, setLink] = useState<string | null>(null);
  const [token, setToken] = useState(initialToken ?? "");
  const [open, setOpen] = useState<OpenChallenge | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(() => {
    challengesApi
      .list()
      .then(setMine)
      .catch(() => setError("Could not load your challenges."));
  }, []);

  useEffect(() => {
    if (!on) return;
    load();
    let live = true;
    (async () => {
      try {
        const ws = (await workspacesApi.list()).data;
        const all: SubjectChoice[] = [];
        for (const w of ws) {
          const page = await subjectsApi.list(w.id, { limit: 100 });
          all.push(...page.data.map((s) => ({ id: s.id, name: s.name })));
        }
        if (live) setSubjects(all);
      } catch {
        // the picker stays empty
      }
    })();
    return () => {
      live = false;
    };
  }, [on, load]);

  if (!on) {
    return <p className="text-muted-foreground text-sm">Friend challenges are not switched on.</p>;
  }

  async function make() {
    setError(null);
    try {
      const c = await challengesApi.create(subject);
      setLink(`${window.location.origin}/challenges?token=${encodeURIComponent(c.token ?? "")}`);
      load();
    } catch {
      setError(
        "Could not make a challenge. A subject needs at least three multiple-choice questions.",
      );
    }
  }

  async function openToken(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    try {
      setOpen(await challengesApi.open(token.trim()));
    } catch {
      setError("That challenge was not found. It may have expired or been withdrawn.");
    }
  }

  return (
    <div className="space-y-6">
      {error ? <p className="text-destructive text-sm">{error}</p> : null}
      <section className="space-y-2">
        <h2 className="text-lg font-semibold">Send a challenge</h2>
        <p className="text-muted-foreground text-sm">
          Three questions from one of your subjects. Your friend only gets those questions, never
          your notes or sources.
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
          <Button size="sm" disabled={!subject} onClick={() => void make()}>
            Make a challenge
          </Button>
        </div>
        {link ? (
          <div className="space-y-1 rounded-lg border p-3 text-sm">
            <p className="font-medium">Link to send (shown only now)</p>
            <code className="block text-xs break-all">{link}</code>
          </div>
        ) : null}
        <ul className="space-y-2 text-sm">
          {(mine ?? []).map((c) => (
            <li
              key={c.id}
              className="flex flex-wrap items-center justify-between gap-2 rounded-lg border p-2"
            >
              <span>
                {c.scores.length === 0
                  ? "No one has answered yet."
                  : `Scores: ${c.scores.map((s) => `${s.correct}/${s.total}`).join(", ")}.`}{" "}
                <span className="text-muted-foreground">
                  Expires {new Date(c.expires_at).toLocaleDateString()}.
                </span>
              </span>
              <Button
                size="sm"
                variant="outline"
                onClick={() =>
                  void challengesApi
                    .revoke(c.id)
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
        <h2 className="text-lg font-semibold">Answer a challenge</h2>
        <form
          onSubmit={(e) => void openToken(e)}
          className="flex flex-wrap items-end gap-2 text-sm"
        >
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
        {open ? <Take open={open} /> : null}
      </section>
    </div>
  );
}
