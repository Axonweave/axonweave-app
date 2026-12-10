import { api } from "../client";
import type { components } from "@/types/api.generated";

type S = components["schemas"];

export type TrustPrivacy = S["TrustPrivacyOut"];
export type TrustSignal = S["TrustSignalOut"];

const enc = encodeURIComponent;

export const trustApi = {
  privacy: () => api.get<TrustPrivacy>("/intelligence/trust/privacy").then((r) => r.data),
  switchSignal: (key: string, on: boolean) =>
    api
      .put<TrustPrivacy>(`/intelligence/trust/privacy/signals/${enc(key)}`, { on })
      .then((r) => r.data),
  deleteSignal: (key: string) =>
    api
      .delete<{ deleted: number }>(`/intelligence/trust/privacy/signals/${enc(key)}`)
      .then((r) => r.data),
};

export type TrustExperiments = S["TrustExperimentOut"];
export type TrustExperimentResult = S["TrustExperimentResultOut"];

export const experimentsApi = {
  get: () => api.get<TrustExperiments>("/intelligence/trust/experiments").then((r) => r.data),
  start: (feature: string, consent: boolean) =>
    api
      .post<TrustExperiments>("/intelligence/trust/experiments", { feature, consent })
      .then((r) => r.data),
  stop: () =>
    api.post<TrustExperiments>("/intelligence/trust/experiments/stop").then((r) => r.data),
};

export type TrustLocalProfile = S["TrustLocalProfileOut"];

export const localProfileApi = {
  get: () => api.get<TrustLocalProfile>("/intelligence/trust/local-profile").then((r) => r.data),
  setEnabled: (enabled: boolean) =>
    api
      .put<TrustLocalProfile>("/intelligence/trust/local-profile", { enabled })
      .then((r) => r.data),
  sendDays: (days: { day: string; events: number }[]) =>
    api
      .put<TrustLocalProfile>("/intelligence/trust/local-profile/days", { days })
      .then((r) => r.data),
  deleteDays: () => api.delete<{ deleted: number }>("/intelligence/trust/local-profile/days"),
};
