"use client";

import { useState } from "react";
import { CreateWorkspaceDialog } from "@/features/workspaces/create-workspace-dialog";
import { PersonalExperiments } from "@/features/intelligence/trust/personal-experiments";
import { ChallengesLink } from "@/features/intelligence/social/challenges-link";
import { MentorLink } from "@/features/intelligence/social/mentor-link";
import { SharedMapsLink } from "@/features/intelligence/social/shared-maps-link";
import { RoomsLink } from "@/features/intelligence/social/rooms-link";
import { WeeklyReportLink } from "@/features/intelligence/experience/weekly-report-link";
import { SessionWrapup } from "@/features/intelligence/experience/session-wrapup";
import { Warmup } from "@/features/intelligence/experience/warmup";
import { SessionComposer } from "@/features/intelligence/experience/session-composer";
import { GentleReturn } from "@/features/intelligence/experience/gentle-return";
import { TodayScreen } from "@/features/intelligence/experience/today-screen";
import { ExamWeekBanner } from "@/features/intelligence/planning/exam-week-banner";
import { CalendarSlots } from "@/features/intelligence/planning/calendar-slots";
import { WeekPlan } from "@/features/intelligence/planning/week-plan";
import { ReadinessCard } from "@/features/intelligence/planning/readiness-card";
import { PressureRehearsal } from "@/features/intelligence/practice/pressure-rehearsal";
import { FormatSuggestion } from "@/features/intelligence/practice/format-suggestion";
import { RecallFeed } from "@/features/intelligence/practice/recall-feed";
import { EffortPoints } from "@/features/intelligence/practice/effort-points";
import { GentleStreak } from "@/features/intelligence/practice/gentle-streak";
import { InsightCards } from "@/features/intelligence/learner-model/insight-cards";
import { QuickActions } from "@/features/dashboard/quick-actions";
import { RecentActivity } from "@/features/dashboard/recent-activity";
import { RecentSubjects } from "@/features/dashboard/recent-subjects";
import { RevisionWidget } from "@/features/dashboard/revision-widget";
import { StatsStrip } from "@/features/dashboard/stats-strip";
import { WelcomeHeader } from "@/features/dashboard/welcome-header";
import { WorkspaceOverview } from "@/features/dashboard/workspace-overview";

export default function DashboardPage() {
  const [createOpen, setCreateOpen] = useState(false);
  // Bumping the key remounts the data sections so they re-fetch after a workspace is created.
  const [version, setVersion] = useState(0);

  return (
    <div className="min-w-0 space-y-8">
      <WelcomeHeader />
      <QuickActions onCreateWorkspace={() => setCreateOpen(true)} />
      <div key={version} className="space-y-8">
        <StatsStrip />
        <GentleReturn />
        <TodayScreen />
        <SessionComposer />
        <Warmup />
        <SessionWrapup />
        <WeeklyReportLink />
        <RoomsLink />
        <ChallengesLink />
        <SharedMapsLink />
        <MentorLink />
        <PersonalExperiments />
        <ExamWeekBanner />
        <ReadinessCard />
        <WeekPlan />
        <CalendarSlots />
        <GentleStreak />
        <EffortPoints />
        <FormatSuggestion />
        <RecallFeed />
        <PressureRehearsal />
        <InsightCards />
        <RevisionWidget />
        <WorkspaceOverview onCreateWorkspace={() => setCreateOpen(true)} />
        <div className="grid gap-8 lg:grid-cols-2">
          <RecentSubjects />
          <RecentActivity />
        </div>
      </div>
      <CreateWorkspaceDialog
        open={createOpen}
        onOpenChange={setCreateOpen}
        onCreated={() => setVersion((v) => v + 1)}
      />
    </div>
  );
}
