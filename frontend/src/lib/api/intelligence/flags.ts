import { api } from "../client";

/** The intelligence feature flags that are on for the current learner. */
export const flagsApi = {
  enabled: () => api.get<{ enabled: string[] }>("/intelligence/flags").then((r) => r.data.enabled),
};
