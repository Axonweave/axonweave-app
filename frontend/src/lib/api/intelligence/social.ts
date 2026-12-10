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

export type SharedMapLink = components["schemas"]["SocialMapOut"];
export type SharedMapSnapshot = components["schemas"]["SocialMapSnapshotOut"];

export const mapsApi = {
  list: () => api.get<SharedMapLink[]>("/intelligence/social/maps").then((r) => r.data),
  create: (subjectId: string, includeNotes: boolean, days: number) =>
    api
      .post<SharedMapLink>("/intelligence/social/maps", {
        subject_id: subjectId,
        include_notes: includeNotes,
        days,
      })
      .then((r) => r.data),
  revoke: (id: string) =>
    api.delete<SharedMapLink[]>(`/intelligence/social/maps/${enc(id)}`).then((r) => r.data),
  view: (token: string) =>
    api.post<SharedMapSnapshot>("/intelligence/social/maps/view", { token }).then((r) => r.data),
};

export type MentorLink = components["schemas"]["SocialDigestOut"];
export type MentorDigestView = components["schemas"]["SocialDigestViewOut"];

export const digestApi = {
  list: () => api.get<MentorLink[]>("/intelligence/social/mentor-digest").then((r) => r.data),
  create: () => api.post<MentorLink>("/intelligence/social/mentor-digest").then((r) => r.data),
  revoke: (id: string) =>
    api.delete<MentorLink[]>(`/intelligence/social/mentor-digest/${enc(id)}`).then((r) => r.data),
  view: (token: string) =>
    api
      .post<MentorDigestView>("/intelligence/social/mentor-digest/view", { token })
      .then((r) => r.data),
};
