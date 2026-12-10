"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { Button } from "@/components/ui/button";
import { welcomeApi, type WelcomeCard as Card } from "@/lib/api/intelligence/experience";
import { useFlags } from "../shared/use-flags";

const KEY = "axonweave.welcome.day";

function today(): string {
  return new Date().toISOString().slice(0, 10);
}

function alreadyShown(): boolean {
  try {
    return window.localStorage.getItem(KEY) === today();
  } catch {
    return false;
  }
}

function markShown(): void {
  try {
    window.localStorage.setItem(KEY, today());
  } catch {
    /* storage can be blocked; the card then simply shows again */
  }
}

/** The first card when the app opens each day: a warm line with the best place to start. Shown once
 *  a day on this device, and only when there is something useful to say. Hidden while off. */
export function WelcomeCard() {
  const { isOn } = useFlags();
  const on = isOn("experience.welcome_card");
  const [card, setCard] = useState<Card | null>(null);

  useEffect(() => {
    if (!on || alreadyShown()) return;
    let live = true;
    welcomeApi
      .get()
      .then((c) => {
        if (live && c.message) setCard(c);
      })
      .catch(() => {});
    return () => {
      live = false;
    };
  }, [on]);

  if (!on || !card) return null;
  const close = () => {
    markShown();
    setCard(null);
  };
  return (
    <section
      role="status"
      aria-label="Welcome"
      className="bg-background fixed right-4 bottom-4 z-40 max-w-sm space-y-2 rounded-lg border p-4 shadow-lg"
    >
      <p className="text-sm">{card.message}</p>
      <div className="flex gap-2">
        {card.href ? (
          <Link
            href={card.href}
            onClick={close}
            className="text-primary text-sm underline underline-offset-2"
          >
            Take me there
          </Link>
        ) : null}
        <Button size="xs" variant="outline" onClick={close}>
          Not now
        </Button>
      </div>
    </section>
  );
}
