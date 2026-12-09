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
