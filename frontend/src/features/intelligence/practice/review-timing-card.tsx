"use client";

import { useEffect, useState } from "react";
import { practiceApi, type ReviewTiming } from "@/lib/api/intelligence/practice";
import { useFlags } from "../shared/use-flags";

/** Shows whether flashcard review dates are fitted to you yet, and what that rests on. */
export function ReviewTimingCard() {
  const { isOn } = useFlags();
  const on = isOn("practice.personal_review_timing");
  const [data, setData] = useState<ReviewTiming | null>(null);

  useEffect(() => {
    if (!on) return;
    let live = true;
    practiceApi
      .reviewTiming()
      .then((d) => {
        if (live) setData(d);
      })
      .catch(() => {});
    return () => {
      live = false;
    };
  }, [on]);

  if (!on || !data) return null;
  return (
    <section className="space-y-1 rounded-lg border p-4" aria-labelledby="review-timing-title">
      <h2 id="review-timing-title" className="text-base font-semibold">
        Your review timing
      </h2>
      {data.basis === "history" ? (
        <p className="text-sm">
          Reviews are timed to your own memory: you recalled{" "}
          {Math.round((data.observed ?? 0) * 100)}% of cards that came due on time ({data.reviews}{" "}
          reviews), so cards are scheduled for about {Math.round(data.retention * 100)}% recall
          instead of {Math.round(data.default_retention * 100)}%.
        </p>
      ) : (
        <p className="text-muted-foreground text-sm">
          Using the standard schedule for now. After about 60 on-time reviews it adjusts to you (
          {data.reviews} so far).
        </p>
      )}
    </section>
  );
}
