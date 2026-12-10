import { api } from "../client";
import type { components } from "@/types/api.generated";

export type TodayScreen = components["schemas"]["ExperienceTodayOut"];

export const experienceApi = {
  today: () => api.get<TodayScreen>("/intelligence/experience/today").then((r) => r.data),
};
