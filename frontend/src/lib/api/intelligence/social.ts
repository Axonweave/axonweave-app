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
