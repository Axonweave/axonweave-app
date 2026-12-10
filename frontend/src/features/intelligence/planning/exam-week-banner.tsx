"use client";

import Link from "next/link";
import { useExamWeek } from "./use-exam-week";

/** A calm banner for the last week before an exam. Hidden unless exam-week mode applies. */
export function ExamWeekBanner() {
  const week = useExamWeek();
  if (!week || !week.active) return null;
  return (
    <section className="rounded-lg border p-4" aria-label="Exam week">
      <p className="text-sm font-medium">
        {week.subject ? `${week.subject}: ` : ""}
        {week.message}
      </p>
      <p className="text-muted-foreground text-xs">
        About {week.suggested_minutes} minutes a day, taken from your own habit.{" "}
        <Link href="/revision-studio" className="underline underline-offset-2">
          Plan a short revision
        </Link>
      </p>
    </section>
  );
}
