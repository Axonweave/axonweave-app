import { api } from "../client";
import type { components } from "@/types/api.generated";

type S = components["schemas"];

export type Onboarding = S["LearnerModelOnboardingOut"];
export type OnboardingInput = S["LearnerModelOnboardingIn"];

export const learnerModelApi = {
  onboarding: () =>
    api.get<Onboarding>("/intelligence/learner_model/onboarding").then((r) => r.data),
  save: (body: OnboardingInput) =>
    api.put<Onboarding>("/intelligence/learner_model/onboarding", body).then((r) => r.data),
  skip: () =>
    api.post<Onboarding>("/intelligence/learner_model/onboarding/skip", {}).then((r) => r.data),
  setExam: (subjectId: string, examDate: string | null) =>
    api
      .put<Onboarding>(
        `/intelligence/learner_model/onboarding/exams/${encodeURIComponent(subjectId)}`,
        {
          exam_date: examDate,
        },
      )
      .then((r) => r.data),
};

export type Calibration = components["schemas"]["LearnerModelCalibrationOut"];

export const calibrationApi = {
  view: () => api.get<Calibration>("/intelligence/learner_model/calibration").then((r) => r.data),
};

export type HiddenStrength = components["schemas"]["LearnerModelStrengthOut"];

export const hiddenStrengthApi = {
  list: () =>
    api.get<HiddenStrength[]>("/intelligence/learner_model/hidden-strengths").then((r) => r.data),
};

export type ConceptMemory = components["schemas"]["LearnerModelMemoryOut"];

export const conceptMemoryApi = {
  list: () =>
    api.get<ConceptMemory[]>("/intelligence/learner_model/concept-memory").then((r) => r.data),
};

export type ConfusablePair = components["schemas"]["LearnerModelPairOut"];

export const interferenceApi = {
  pairs: (subjectId: string) =>
    api
      .get<ConfusablePair[]>(
        `/intelligence/learner_model/subjects/${encodeURIComponent(subjectId)}/interference`,
      )
      .then((r) => r.data),
};

export type MisconceptionCluster = components["schemas"]["LearnerModelClusterOut"];

export const misconceptionApi = {
  list: (subjectId: string) =>
    api
      .get<MisconceptionCluster[]>(
        `/intelligence/learner_model/subjects/${encodeURIComponent(subjectId)}/misconceptions`,
      )
      .then((r) => r.data),
  refresh: (subjectId: string) =>
    api
      .post<MisconceptionCluster[]>(
        `/intelligence/learner_model/subjects/${encodeURIComponent(subjectId)}/misconceptions/refresh`,
        {},
      )
      .then((r) => r.data),
};

export type InsightCard = components["schemas"]["LearnerModelInsightOut"];

export const insightApi = {
  list: () => api.get<InsightCard[]>("/intelligence/learner_model/insights").then((r) => r.data),
  dismiss: (key: string) =>
    api.delete<null>(`/intelligence/learner_model/insights/${encodeURIComponent(key)}`),
};

export type Energy = components["schemas"]["LearnerModelEnergyOut"];

export const energyApi = {
  current: () => api.get<Energy>("/intelligence/learner_model/energy").then((r) => r.data),
  save: (level: number) =>
    api.put<Energy>("/intelligence/learner_model/energy", { level }).then((r) => r.data),
};
