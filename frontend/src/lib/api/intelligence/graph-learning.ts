import { api } from "../client";
import type { components } from "@/types/api.generated";

export type GraphLinks = components["schemas"]["GraphLinksOut"];
export type GraphLink = components["schemas"]["GraphLinkOut"];
export type GraphChoice = components["schemas"]["GraphChoiceIn"];

const enc = encodeURIComponent;

export const graphLearningApi = {
  links: (conceptId: string) =>
    api
      .get<GraphLinks>(`/intelligence/graph-learning/concepts/${enc(conceptId)}/links`)
      .then((r) => r.data),
  choose: (conceptId: string, body: GraphChoice) =>
    api
      .put<GraphLinks>(`/intelligence/graph-learning/concepts/${enc(conceptId)}/links`, body)
      .then((r) => r.data),
  undo: (conceptId: string, choiceId: string) =>
    api
      .delete<GraphLinks>(
        `/intelligence/graph-learning/concepts/${enc(conceptId)}/links/${enc(choiceId)}`,
      )
      .then((r) => r.data),
};

export type RelatedConcepts = components["schemas"]["GraphRelatedListOut"];

export const relatedApi = {
  get: (conceptId: string) =>
    api
      .get<RelatedConcepts>(`/intelligence/graph-learning/concepts/${enc(conceptId)}/related`)
      .then((r) => r.data),
};
