import { api } from "../client";
import type { components } from "@/types/api.generated";

export type TodayScreen = components["schemas"]["ExperienceTodayOut"];

export const experienceApi = {
  today: () => api.get<TodayScreen>("/intelligence/experience/today").then((r) => r.data),
};

export type WelcomeCard = components["schemas"]["ExperienceWelcomeOut"];

export const welcomeApi = {
  get: () => api.get<WelcomeCard>("/intelligence/experience/welcome").then((r) => r.data),
};

export type ComposedSession = components["schemas"]["ExperienceSessionOut"];

export const sessionApi = {
  build: (minutes: number) =>
    api
      .get<ComposedSession>(`/intelligence/experience/session?minutes=${minutes}`)
      .then((r) => r.data),
};

export type Warmup = components["schemas"]["ExperienceWarmupOut"];

export const warmupApi = {
  get: () => api.get<Warmup>("/intelligence/experience/warmup").then((r) => r.data),
};

export type Wrapup = components["schemas"]["ExperienceWrapupOut"];

export const wrapupApi = {
  get: () => api.get<Wrapup>("/intelligence/experience/wrapup").then((r) => r.data),
};

export type WinMoment = components["schemas"]["ExperienceWinOut"];

export const winApi = {
  check: () => api.post<WinMoment>("/intelligence/experience/win/check").then((r) => r.data),
};

export type GentleReturn = components["schemas"]["ExperienceReturnOut"];

export const returnApi = {
  get: () => api.get<GentleReturn>("/intelligence/experience/gentle-return").then((r) => r.data),
};

export type WeeklyReport = components["schemas"]["ExperienceReportOut"];

export const reportApi = {
  get: () => api.get<WeeklyReport>("/intelligence/experience/weekly-report").then((r) => r.data),
};
