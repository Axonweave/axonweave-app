import { api } from "../client";
import type { components } from "@/types/api.generated";

export type ReviewTiming = components["schemas"]["PracticeTimingOut"];

export const practiceApi = {
  reviewTiming: () =>
    api.get<ReviewTiming>("/intelligence/practice/review-timing").then((r) => r.data),
};
