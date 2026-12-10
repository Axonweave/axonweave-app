import { WeeklyReport } from "@/features/intelligence/experience/weekly-report";

export default function WeeklyReportPage() {
  return (
    <div className="min-w-0 space-y-4">
      <div>
        <h1 className="text-foreground text-2xl font-semibold">Your week</h1>
        <p className="text-muted-foreground mt-1 text-sm">
          Your own numbers, compared only with your own last week.
        </p>
      </div>
      <WeeklyReport />
    </div>
  );
}
