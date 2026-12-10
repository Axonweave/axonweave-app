import { api } from "../client";
import type { components } from "@/types/api.generated";

export type InputAvailability = components["schemas"]["InputsAvailabilityOut"];
export type InputKind = "screenshot-doubt" | "handwritten-notes" | "lecture-audio";

export const inputsApi = {
  availability: (kind: InputKind) =>
    api.get<InputAvailability>(`/intelligence/inputs/${kind}`).then((r) => r.data),
};
