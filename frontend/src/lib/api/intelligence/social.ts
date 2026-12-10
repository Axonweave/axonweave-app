import { api } from "../client";
import type { components } from "@/types/api.generated";

export type StudyRoom = components["schemas"]["SocialRoomOut"];

const enc = encodeURIComponent;

export const roomsApi = {
  list: () => api.get<StudyRoom[]>("/intelligence/social/rooms").then((r) => r.data),
  create: (name: string) =>
    api.post<StudyRoom>("/intelligence/social/rooms", { name: name || null }).then((r) => r.data),
  join: (token: string) =>
    api.post<StudyRoom>("/intelligence/social/rooms/join", { token }).then((r) => r.data),
  heartbeat: (id: string) =>
    api.post<StudyRoom>(`/intelligence/social/rooms/${enc(id)}/heartbeat`).then((r) => r.data),
  leave: (id: string) =>
    api.post<StudyRoom[]>(`/intelligence/social/rooms/${enc(id)}/leave`).then((r) => r.data),
  revoke: (id: string) =>
    api.post<StudyRoom[]>(`/intelligence/social/rooms/${enc(id)}/revoke`).then((r) => r.data),
};

export type Challenge = components["schemas"]["SocialChallengeOut"];
export type OpenChallenge = components["schemas"]["SocialOpenOut"];
export type ChallengeAnswer = components["schemas"]["SocialAnswerOut"];

export const challengesApi = {
  list: () => api.get<Challenge[]>("/intelligence/social/challenges").then((r) => r.data),
  create: (subjectId: string) =>
    api
      .post<Challenge>("/intelligence/social/challenges", { subject_id: subjectId })
      .then((r) => r.data),
  revoke: (id: string) =>
    api.delete<Challenge[]>(`/intelligence/social/challenges/${enc(id)}`).then((r) => r.data),
  open: (token: string) =>
    api.post<OpenChallenge>("/intelligence/social/challenges/open", { token }).then((r) => r.data),
  answer: (id: string, answers: (string | null)[]) =>
    api
      .post<ChallengeAnswer>(`/intelligence/social/challenges/${enc(id)}/answer`, { answers })
      .then((r) => r.data),
};
