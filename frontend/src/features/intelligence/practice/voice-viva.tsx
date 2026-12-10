"use client";

import { useRef, useState } from "react";
import { Button } from "@/components/ui/button";
import { vivaApi, type VivaQuestion } from "@/lib/api/intelligence/practice";
import { teachBackApi, type TeachBackResult } from "@/lib/api/intelligence/tutor-policy";
import { useFlags } from "../shared/use-flags";

interface Recognition {
  lang: string;
  interimResults: boolean;
  onresult: ((e: { results: ArrayLike<ArrayLike<{ transcript: string }>> }) => void) | null;
  onend: (() => void) | null;
  onerror: (() => void) | null;
  start(): void;
  stop(): void;
}
type RecognitionCtor = new () => Recognition;

function recognitionCtor(): RecognitionCtor | null {
  if (typeof window === "undefined") return null;
  const w = window as unknown as {
    SpeechRecognition?: RecognitionCtor;
    webkitSpeechRecognition?: RecognitionCtor;
  };
  return w.SpeechRecognition ?? w.webkitSpeechRecognition ?? null;
}

/** A short spoken exam on a concept. The question is read from the source; you answer aloud (the
 *  browser's own speech recognition, when it has one) or by typing. Audio never leaves your
 *  browser and is not stored; only the typed or recognised text is marked. Hidden while off. */
export function VoiceViva({ conceptId }: { conceptId: string }) {
  const { isOn } = useFlags();
  const [q, setQ] = useState<VivaQuestion | null>(null);
  const [answer, setAnswer] = useState("");
  const [listening, setListening] = useState(false);
  const [result, setResult] = useState<TeachBackResult | null>(null);
  const [state, setState] = useState<"idle" | "busy" | "none">("idle");
  const rec = useRef<Recognition | null>(null);

  if (!isOn("practice.voice_viva")) return null;
  const speechOk = recognitionCtor() !== null;

  async function ask() {
    setState("busy");
    setResult(null);
    setAnswer("");
    try {
      const next = await vivaApi.question(conceptId);
      setQ(next);
      setState("idle");
      if ("speechSynthesis" in window) {
        window.speechSynthesis.cancel();
        window.speechSynthesis.speak(new SpeechSynthesisUtterance(next.question));
      }
    } catch {
      setQ(null);
      setState("none");
    }
  }

  function listen() {
    const Ctor = recognitionCtor();
    if (!Ctor) return;
    const r = new Ctor();
    r.lang = navigator.language || "en-US";
    r.interimResults = false;
    r.onresult = (e) => {
      const text = Array.from(e.results)
        .map((x) => x[0]?.transcript ?? "")
        .join(" ");
      setAnswer((a) => `${a} ${text}`.trim());
    };
    r.onend = () => setListening(false);
    r.onerror = () => setListening(false);
    rec.current = r;
    setListening(true);
    r.start();
  }

  async function mark() {
    setState("busy");
    try {
      setResult(await teachBackApi.grade(conceptId, answer));
      setState("idle");
    } catch {
      setState("none");
    }
  }

  if (!q) {
    return (
      <div className="space-y-1">
        <Button
          type="button"
          size="sm"
          variant="outline"
          disabled={state === "busy"}
          onClick={() => void ask()}
        >
          {state === "busy" ? "Preparing…" : "Oral exam"}
        </Button>
        {state === "none" ? (
          <p className="text-muted-foreground text-xs">Not available for this concept right now.</p>
        ) : null}
      </div>
    );
  }
  return (
    <section className="border-border space-y-2 rounded-md border p-3" aria-label="Oral exam">
      <p className="text-sm font-medium">{q.question}</p>
      <label htmlFor="viva-answer" className="sr-only">
        Your answer
      </label>
      <textarea
        id="viva-answer"
        rows={3}
        maxLength={2000}
        value={answer}
        onChange={(e) => setAnswer(e.target.value)}
        className="border-input bg-background w-full rounded-md border p-2 text-sm"
      />
      <div className="flex flex-wrap gap-2">
        {speechOk ? (
          <Button
            type="button"
            size="sm"
            variant="outline"
            onClick={() => (listening ? rec.current?.stop() : listen())}
          >
            {listening ? "Stop listening" : "Answer aloud"}
          </Button>
        ) : (
          <span className="text-muted-foreground text-xs">
            Your browser has no speech recognition, so type your answer.
          </span>
        )}
        <Button
          type="button"
          size="sm"
          disabled={!answer.trim() || state === "busy"}
          onClick={() => void mark()}
        >
          Get feedback
        </Button>
        <Button type="button" size="sm" variant="outline" onClick={() => void ask()}>
          Another question
        </Button>
      </div>
      {state === "none" ? (
        <p role="alert" className="text-destructive text-xs">
          Could not mark that. Try again later.
        </p>
      ) : null}
      {result ? (
        <div role="status" className="space-y-1 text-sm">
          <p className="font-medium">
            You covered {Math.round(result.score * 100)}% of the key ideas.
          </p>
          {result.missing.length > 0 ? (
            <ul className="list-disc pl-5">
              {result.missing.map((m) => (
                <li key={m.id}>{m.point}</li>
              ))}
            </ul>
          ) : null}
        </div>
      ) : null}
    </section>
  );
}
