import { api } from "../client";
import type { components } from "@/types/api.generated";

export type ReadinessForecast = components["schemas"]["PlanningForecastOut"];

export const planningApi = {
  forecast: () =>
    api.get<ReadinessForecast[]>("/intelligence/planning/forecast").then((r) => r.data),
};

export type ExamWeek = components["schemas"]["PlanningExamWeekOut"];

export const examWeekApi = {
  get: () => api.get<ExamWeek>("/intelligence/planning/exam-week").then((r) => r.data),
};

export type WeekPlan = components["schemas"]["PlanningWeekOut"];

export const weekApi = {
  get: (minutes: number) =>
    api.get<WeekPlan>(`/intelligence/planning/week?minutes=${minutes}`).then((r) => r.data),
};

export type CalendarSummary = components["schemas"]["PlanningCalendarOut"];
export type FreeSlots = components["schemas"]["PlanningSlotsOut"];

export const calendarApi = {
  upload: (ics: string) =>
    api.put<CalendarSummary>("/intelligence/planning/calendar", { ics }).then((r) => r.data),
  slots: (minutes: number) =>
    api
      .get<FreeSlots>(`/intelligence/planning/calendar/slots?minutes=${minutes}`)
      .then((r) => r.data),
  remove: () => api.delete<void>("/intelligence/planning/calendar"),
};
