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
