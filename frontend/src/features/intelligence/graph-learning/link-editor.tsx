"use client";

import { useCallback, useEffect, useState } from "react";
import { Button } from "@/components/ui/button";
import { knowledgeApi, RELATIONSHIP_LABELS } from "@/lib/api/knowledge";
import { graphLearningApi, type GraphLinks } from "@/lib/api/intelligence/graph-learning";
import { useFlags } from "../shared/use-flags";

const FIELD = "border-input bg-background rounded-md border px-2 py-1 text-sm";

/** Your own corrections to the links around a concept: keep, hide or add a link, with your own
 *  wording. They are saved for you only; the extracted map itself is never changed. */
export function LinkEditor({ conceptId }: { conceptId: string }) {
  const { isOn } = useFlags();
  const on = isOn("graph_learning.learner_graph");
  const [data, setData] = useState<GraphLinks | null>(null);
  const [error, setError] = useState(false);
  const [adding, setAdding] = useState(false);
  const [q, setQ] = useState("");
  const [found, setFound] = useState<{ id: string; name: string }[]>([]);
  const [other, setOther] = useState("");
  const [relation, setRelation] = useState("RELATED_TO");
  const [label, setLabel] = useState("");

  const load = useCallback(() => {
    graphLearningApi
      .links(conceptId)
      .then(setData)
      .catch(() => setError(true));
  }, [conceptId]);

  useEffect(() => {
    if (!on) return;
    load();
  }, [on, load]);

  useEffect(() => {
    if (!on || !adding || q.trim().length < 2) return;
    let live = true;
    const t = setTimeout(() => {
      knowledgeApi
        .listNodes({ q: q.trim(), limit: 8 })
        .then((p) => {
          if (live) setFound(p.data.filter((n) => n.id !== conceptId));
        })
        .catch(() => {});
    }, 250);
    return () => {
      live = false;
      clearTimeout(t);
    };
  }, [on, adding, q, conceptId]);

  if (!on) return null;
  const current = data && data.concept_id === conceptId ? data : null;
  const options = adding && q.trim().length >= 2 ? found : [];

  async function act(
    otherId: string,
    rel: string,
    outgoing: boolean,
    action: "accept" | "reject" | "add",
    text?: string | null,
  ) {
    setError(false);
    try {
      setData(
        await graphLearningApi.choose(conceptId, {
          other_id: otherId,
          relationship_type: rel,
          outgoing,
          action,
          label: text ?? null,
        }),
      );
    } catch {
      setError(true);
    }
  }

  async function undo(choiceId: string) {
    setError(false);
    try {
      setData(await graphLearningApi.undo(conceptId, choiceId));
    } catch {
      setError(true);
    }
  }

  async function submitAdd(e: React.FormEvent) {
    e.preventDefault();
    if (!other) return;
    await act(other, relation, true, "add", label.trim() || null);
    setAdding(false);
    setQ("");
    setOther("");
    setLabel("");
  }

  return (
    <section className="space-y-2 rounded-lg border p-3" aria-label="Your links">
      <h4 className="text-sm font-semibold">Your links</h4>
      <p className="text-muted-foreground text-xs">
        Keep, hide or add links. This is only your view; nothing else changes.
      </p>
      {error ? <p className="text-destructive text-xs">That did not work. Try again.</p> : null}
      <ul className="space-y-2">
        {(current?.links ?? []).map((l) => (
          <li
            key={`${l.other_id}-${l.relationship_type}-${l.outgoing}`}
            className="space-y-1 text-sm"
          >
            <div className={l.status === "rejected" ? "text-muted-foreground line-through" : ""}>
              {l.outgoing ? "" : `${l.other_name} `}
              <span className="text-muted-foreground">
                {RELATIONSHIP_LABELS[l.relationship_type] ?? l.relationship_type}
              </span>{" "}
              {l.outgoing ? l.other_name : current?.name}
              {l.label ? <span className="text-muted-foreground"> · “{l.label}”</span> : null}
              {l.origin === "learner" ? (
                <span className="text-muted-foreground"> · added by you</span>
              ) : null}
            </div>
            <div className="flex flex-wrap gap-1">
              {l.status === "extracted" ? (
                <>
                  <Button
                    size="sm"
                    variant="outline"
                    onClick={() =>
                      void act(l.other_id, l.relationship_type, l.outgoing, "accept", l.label)
                    }
                  >
                    Keep
                  </Button>
                  <Button
                    size="sm"
                    variant="outline"
                    onClick={() =>
                      void act(l.other_id, l.relationship_type, l.outgoing, "reject", l.label)
                    }
                  >
                    Hide
                  </Button>
                </>
              ) : null}
              {l.choice_id ? (
                <Button size="sm" variant="ghost" onClick={() => void undo(l.choice_id as string)}>
                  {l.status === "added" ? "Remove" : "Undo"}
                </Button>
              ) : null}
            </div>
          </li>
        ))}
      </ul>
      {current && current.links.length === 0 ? (
        <p className="text-muted-foreground text-xs">No links on this concept yet.</p>
      ) : null}
      {adding ? (
        <form onSubmit={(e) => void submitAdd(e)} className="space-y-2">
          <label className="block text-xs" htmlFor="link-search">
            Find a concept
          </label>
          <input
            id="link-search"
            className={`${FIELD} w-full`}
            value={q}
            onChange={(e) => setQ(e.target.value)}
          />
          {options.length > 0 ? (
            <select
              className={`${FIELD} w-full`}
              aria-label="Concept to link"
              value={other}
              onChange={(e) => setOther(e.target.value)}
            >
              <option value="">Choose…</option>
              {options.map((n) => (
                <option key={n.id} value={n.id}>
                  {n.name}
                </option>
              ))}
            </select>
          ) : null}
          <select
            className={`${FIELD} w-full`}
            aria-label="How they connect"
            value={relation}
            onChange={(e) => setRelation(e.target.value)}
          >
            {Object.entries(RELATIONSHIP_LABELS).map(([k, v]) => (
              <option key={k} value={k}>
                {v}
              </option>
            ))}
          </select>
          <input
            className={`${FIELD} w-full`}
            placeholder="Your own words (optional)"
            maxLength={120}
            value={label}
            onChange={(e) => setLabel(e.target.value)}
          />
          <div className="flex gap-2">
            <Button size="sm" type="submit" disabled={!other}>
              Add link
            </Button>
            <Button size="sm" type="button" variant="ghost" onClick={() => setAdding(false)}>
              Cancel
            </Button>
          </div>
        </form>
      ) : (
        <Button size="sm" variant="outline" onClick={() => setAdding(true)}>
          Add a link
        </Button>
      )}
    </section>
  );
}
