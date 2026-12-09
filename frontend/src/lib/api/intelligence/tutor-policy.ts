import { api } from "../client";
import type { components } from "@/types/api.generated";

export type TryFirstState = components["schemas"]["TutorPolicyTryFirstOut"];
export type TryFirstMode = TryFirstState["mode"];

export const tutorPolicyApi = {
  tryFirst: () =>
    api.get<TryFirstState>("/intelligence/tutor_policy/try-first").then((r) => r.data),
  setTryFirst: (mode: TryFirstMode) =>
    api.put<TryFirstState>("/intelligence/tutor_policy/try-first", { mode }).then((r) => r.data),
};
