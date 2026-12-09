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

export type CardSet = components["schemas"]["TutorPolicySetOut"];

export const doubtCardApi = {
  sets: () => api.get<CardSet[]>("/intelligence/tutor_policy/card-sets").then((r) => r.data),
  make: (body: { messageId: string; setId: string; passage: string; explanation: string }) =>
    api
      .post<{ card_id: string; set_id: string }>("/intelligence/tutor_policy/doubt-card", {
        message_id: body.messageId,
        set_id: body.setId,
        passage: body.passage,
        explanation: body.explanation,
      })
      .then((r) => r.data),
};

export type TeachBackResult = components["schemas"]["TutorPolicyTeachBackOut"];

export const teachBackApi = {
  grade: (conceptId: string, explanation: string) =>
    api
      .post<TeachBackResult>("/intelligence/tutor_policy/teach-back", {
        concept_id: conceptId,
        explanation,
      })
      .then((r) => r.data),
};
