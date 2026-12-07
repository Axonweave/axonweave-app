import { api } from "./client";
import type { components } from "@/types/api.generated";

type S = components["schemas"];

export type LearnerLabSettings = S["LearnerLabSettingsOut"];
export type LearnerLabProfile = S["LearnerLabProfileOut"];
export type LearnerLabEvent = S["LearnerLabEventIn"];

export const learnerLabApi = {
  settings: () => api.get<LearnerLabSettings>("/learner/settings").then((r) => r.data),
  setTracking: (trackingEnabled: boolean) =>
    api
      .put<LearnerLabSettings>("/learner/settings", { tracking_enabled: trackingEnabled })
      .then((r) => r.data),
  profile: () => api.get<LearnerLabProfile>("/learner/profile").then((r) => r.data),
  deleteAll: () => api.delete<{ deleted: number }>("/learner/events").then((r) => r.data),
  sendEvents: (events: LearnerLabEvent[]) =>
    api.post<{ recorded: number }>("/learner/events/batch", { events }).then((r) => r.data),
};
