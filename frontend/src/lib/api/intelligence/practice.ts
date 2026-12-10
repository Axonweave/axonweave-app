import { api } from "../client";
import type { components } from "@/types/api.generated";

export type ReviewTiming = components["schemas"]["PracticeTimingOut"];

export const practiceApi = {
  reviewTiming: () =>
    api.get<ReviewTiming>("/intelligence/practice/review-timing").then((r) => r.data),
};

export type FadedNote = components["schemas"]["PracticeFadeOut"];

export const fadingApi = {
  fade: (subjectId: string, noteId: string) =>
    api
      .post<FadedNote>("/intelligence/practice/fade", { subject_id: subjectId, note_id: noteId })
      .then((r) => r.data),
};

export type ConceptMix = components["schemas"]["PracticeConceptMixOut"];

export const interleavingApi = {
  mix: (subjectId: string) =>
    api
      .get<ConceptMix[]>(
        `/intelligence/practice/subjects/${encodeURIComponent(subjectId)}/interleaving`,
      )
      .then((r) => r.data),
};

export type ThinkingRatio = components["schemas"]["PracticeRatioOut"];

export const thinkingRatioApi = {
  get: (conversationId: string) =>
    api
      .get<ThinkingRatio>(
        `/intelligence/practice/conversations/${encodeURIComponent(conversationId)}/thinking-ratio`,
      )
      .then((r) => r.data),
};

export type GentleStreak = components["schemas"]["PracticeStreakOut"];

export const streakApi = {
  get: () => api.get<GentleStreak>("/intelligence/practice/streak").then((r) => r.data),
};

export type EffortPoints = components["schemas"]["PracticeEffortOut"];

export const effortApi = {
  get: () => api.get<EffortPoints>("/intelligence/practice/effort").then((r) => r.data),
};

export type AdaptivePicks = components["schemas"]["PracticeAdaptiveOut"];

export const adaptiveApi = {
  get: (quizId: string) =>
    api.get<AdaptivePicks>(`/intelligence/practice/quizzes/${quizId}/adaptive`).then((r) => r.data),
};

export type NoteRewriteState = components["schemas"]["PracticeRewriteStateOut"];

export const rewriteApi = {
  get: (noteId: string) =>
    api.get<NoteRewriteState>(`/intelligence/practice/notes/${noteId}/rewrite`).then((r) => r.data),
  make: (noteId: string) =>
    api
      .post<NoteRewriteState>(`/intelligence/practice/notes/${noteId}/rewrite`)
      .then((r) => r.data),
};

export type FlawExercise = components["schemas"]["PracticeFlawOut"];
export type FlawResult = components["schemas"]["PracticeFlawAnswerOut"];

export const spotApi = {
  start: (conceptId: string) =>
    api
      .post<FlawExercise>("/intelligence/practice/spot-mistake", { concept_id: conceptId })
      .then((r) => r.data),
  answer: (id: string, choice: number) =>
    api
      .post<FlawResult>(`/intelligence/practice/spot-mistake/${id}/answer`, { choice })
      .then((r) => r.data),
};

export type RecallFeed = components["schemas"]["PracticeFeedOut"];

export const feedApi = {
  get: () => api.get<RecallFeed>("/intelligence/practice/recall-feed").then((r) => r.data),
};

export type PressureSet = components["schemas"]["PracticePressureOut"];

export const pressureApi = {
  get: (minutes: number) =>
    api.get<PressureSet>(`/intelligence/practice/pressure?minutes=${minutes}`).then((r) => r.data),
  debrief: (total: number, got: number, unanswered: number) =>
    api
      .get<{ message: string }>(
        `/intelligence/practice/pressure/debrief?total=${total}&got=${got}&unanswered=${unanswered}`,
      )
      .then((r) => r.data.message),
};

export type StudyFormat = components["schemas"]["PracticeFormatOut"];

export const formatApi = {
  get: () => api.get<StudyFormat>("/intelligence/practice/format").then((r) => r.data),
};

export type VivaQuestion = components["schemas"]["PracticeVivaQuestionOut"];

export const vivaApi = {
  question: (conceptId: string) =>
    api
      .post<VivaQuestion>("/intelligence/practice/viva/question", { concept_id: conceptId })
      .then((r) => r.data),
};
