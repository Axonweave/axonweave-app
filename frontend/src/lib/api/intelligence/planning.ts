import { api } from "../client";
import type { components } from "@/types/api.generated";

export type ReadinessForecast = components["schemas"]["PlanningForecastOut"];

export const planningApi = {
  forecast: () =>
    api.get<ReadinessForecast[]>("/intelligence/planning/forecast").then((r) => r.data),
};
