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

export type LanguageMix = components["schemas"]["TutorPolicyLanguageOut"];

export const languageApi = {
  get: () => api.get<LanguageMix>("/intelligence/tutor_policy/language").then((r) => r.data),
  set: (mix: string) =>
    api.put<LanguageMix>("/intelligence/tutor_policy/language", { mix }).then((r) => r.data),
};

export type DoubtCheck = components["schemas"]["TutorPolicyCheckOut"];
export type DoubtCheckResult = components["schemas"]["TutorPolicyCheckAnswerOut"];

export const doubtCheckApi = {
  start: (messageId: string, selectedText: string) =>
    api
      .post<DoubtCheck>("/intelligence/tutor_policy/doubt-check", {
        message_id: messageId,
        selected_text: selectedText,
      })
      .then((r) => r.data),
  answer: (id: string, choice: number) =>
    api
      .post<DoubtCheckResult>(`/intelligence/tutor_policy/doubt-check/${id}/answer`, { choice })
      .then((r) => r.data),
};
