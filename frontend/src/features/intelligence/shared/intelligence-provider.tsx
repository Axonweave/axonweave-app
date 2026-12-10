"use client";

import { usePathname } from "next/navigation";
import { useEffect, useRef } from "react";
import { flush, track } from "./event-sender";

const ID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;

/** A page token from a path: ids are dropped, so "/subjects/<id>/chapters" becomes
 *  "subjects.chapters". Never contains anything the learner typed. */
export function pageToken(pathname: string): string {
  const parts = pathname
    .split("/")
    .filter((p) => p && !ID.test(p))
    .map((p) => p.toLowerCase().replace(/[^a-z0-9_-]/g, ""))
    .filter(Boolean);
  return (parts.join(".") || "home").slice(0, 40);
}

/** Records which screens are opened and when a session starts and ends. It renders nothing and
 *  sends nothing unless the flag is on, the learner allowed tracking and the signal is on. */
export function IntelligenceProvider() {
  const pathname = usePathname();
  const started = useRef<number | null>(null);

  useEffect(() => {
    const begin = () => {
      if (started.current === null) {
        started.current = Date.now();
        track({ kind: "session_start", source: "app", hints_used: 0, meta: {} });
      }
    };
    const end = () => {
      if (started.current !== null) {
        const seconds = Math.min(Math.round((Date.now() - started.current) / 1000), 86_400);
        track({ kind: "session_end", source: "app", hints_used: 0, meta: { seconds } });
        started.current = null;
      }
      void flush(true);
    };
    const onVisibility = () => (document.visibilityState === "hidden" ? end() : begin());
    begin();
    document.addEventListener("visibilitychange", onVisibility);
    window.addEventListener("pagehide", end);
    return () => {
      document.removeEventListener("visibilitychange", onVisibility);
      window.removeEventListener("pagehide", end);
    };
  }, []);

  useEffect(() => {
    track({ kind: "page_open", source: "app", hints_used: 0, meta: { page: pageToken(pathname) } });
  }, [pathname]);

  return null;
}
