import { api } from "../client";
import type { components } from "@/types/api.generated";

type S = components["schemas"];

export type UsageEvent = S["UsageSignalsEventIn"];
export type UsageSignalsList = S["UsageSignalsListOut"];
export type UsageSignal = S["UsageSignalsSignalOut"];

export const usageSignalsApi = {
  signals: () =>
    api.get<UsageSignalsList>("/intelligence/usage_signals/signals").then((r) => r.data),
  send: (events: UsageEvent[], keepalive = false) =>
    api
      .post<{ recorded: number }>("/intelligence/usage_signals/events", { events }, { keepalive })
      .then((r) => r.data),
};

export type UsageShaky = S["UsageSignalsShakyOut"];

export const responseTimeApi = {
  shaky: () => api.get<UsageShaky>("/intelligence/usage_signals/response-time").then((r) => r.data),
};

export type EnactmentCheck = S["UsageSignalsEnactmentOut"];

export const enactmentApi = {
  check: () =>
    api.post<EnactmentCheck>("/intelligence/usage_signals/enactment-check", {}).then((r) => r.data),
};

export type AttentionAdvice = S["UsageSignalsAttentionOut"];

export const attentionApi = {
  advice: () =>
    api.get<AttentionAdvice>("/intelligence/usage_signals/attention").then((r) => r.data),
};

export type RepairStyles = S["UsageSignalsRepairOut"];

export const repairApi = {
  styles: () =>
    api.get<RepairStyles>("/intelligence/usage_signals/repair-styles").then((r) => r.data),
};

export type MyDoubt = S["UsageSignalsDoubtOut"];

export const doubtedApi = {
  mine: () =>
    api.get<MyDoubt[]>("/intelligence/usage_signals/doubted-passages").then((r) => r.data),
};
