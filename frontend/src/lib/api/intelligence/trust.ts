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
