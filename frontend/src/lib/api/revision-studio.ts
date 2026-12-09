import { api } from "./client";
import type { components } from "@/types/api.generated";

type S = components["schemas"];

export type StudioOverview = S["StudioOverviewOut"];
export type StudioTopicSummary = S["StudioTopicSummaryOut"];
export type StudioTopic = S["StudioTopicDetailOut"];
export type StudioNote = S["StudioNoteOut"];
export type StudioEdge = S["StudioEdgeOut"];
export type StudioMastery = S["StudioMasterySummaryOut"];
export type StudioRecall = S["StudioRecallOut"];
export type StudioRefresh = S["StudioRefreshOut"];
export type StudioSession = S["StudioSessionOut"];
export type StudioSessionItem = S["StudioSessionItemOut"];
export type StudioLayout = StudioTopic["layout_type"];
export type StudioState = StudioNote["state"];
export type RecallResult = "got_it" | "forgot";
export type Confidence = "sure" | "unsure" | "guess";

const enc = encodeURIComponent;
const base = (subjectId: string) => `/subjects/${enc(subjectId)}/revision-studio`;

export const LAYOUT_LABELS: Record<StudioLayout, string> = {
  contrast: "Contrast (two sides)",
  cycle: "Cycle (loop)",
  tree: "Tree (hierarchy)",
  flow: "Flow (in order)",
  web: "Web (hub)",
  cluster: "Cluster",
};

export const studioApi = {
  overview: (subjectId: string) => api.get<StudioOverview>(base(subjectId)).then((r) => r.data),
  topic: (subjectId: string, topicId: string) =>
    api.get<StudioTopic>(`${base(subjectId)}/topics/${enc(topicId)}`).then((r) => r.data),
  setLayout: (subjectId: string, topicId: string, layout: StudioLayout | null) =>
    api
      .patch<StudioTopic>(`${base(subjectId)}/topics/${enc(topicId)}`, {
        layout_override: layout,
      })
      .then((r) => r.data),
  editNote: (subjectId: string, noteId: string, body: string) =>
    api.patch<StudioNote>(`${base(subjectId)}/notes/${enc(noteId)}`, { body }).then((r) => r.data),
  recall: (subjectId: string, noteId: string, result: RecallResult, confidence?: Confidence) =>
    api
      .post<StudioRecall>(`${base(subjectId)}/notes/${enc(noteId)}/recall`, { result, confidence })
      .then((r) => r.data),
  visit: (subjectId: string) => api.post<unknown>(`${base(subjectId)}/visit`).then(() => undefined),
  markSeen: (subjectId: string, noteId: string) =>
    api.post<StudioNote>(`${base(subjectId)}/notes/${enc(noteId)}/seen`).then((r) => r.data),
  session: (subjectId: string) =>
    api.get<StudioSession>(`${base(subjectId)}/session`).then((r) => r.data),
  refresh: (subjectId: string) =>
    api.post<StudioRefresh>(`${base(subjectId)}/refresh`).then((r) => r.data),
};
