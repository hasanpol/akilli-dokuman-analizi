import { useQuery } from "@tanstack/react-query";
import { request } from "@/lib/api";

import type { components } from "@/types/api.gen";
type Schema = components["schemas"];
export type Conversation = Schema["ConversationOut"];
export type DocumentInfo = Schema["DocumentOut"];
export type Job = Schema["JobOut"];
export type Model = Schema["ModelStatusOut"];
export const states = {
  ready: "Hazır",
  loading: "Yükleniyor",
  offline: "Kapalı",
  missing: "Kurulu değil",
};

/** "Ministral 3B · hızlı" → "Ministral 3B": seçim kutusunda yalnız modelin adı görünür;
 * açıklama ve durum ipucunda (title), durum ayrıca renkli noktada. */
export function shortName(label: string) {
  return label.split(" · ")[0];
}

export function useList<T>(name: string, interval?: number) {
  return useQuery({
    queryKey: [name],
    queryFn: ({ signal }) => request<T[]>("/" + name, { signal }),
    refetchInterval: interval,
  });
}
/** Süren iş varken bu aralıkla bakılır (ms); iş yokken hiç bakılmaz (F11.3). */
export const ACTIVE_JOB_POLL_MS = 400;
export function jobsActive(jobs: Job[] | undefined): boolean {
  return !!jobs?.some((j) => j.status === "running" || j.status === "queued");
}

/** Yükleme işleri. Eskiden üç bileşen 1–3 sn aralıkla ayrı ayrı yokluyordu; biten doküman
 * listeye bu gecikmeyle düşüyordu. Artık tek sorgu: süren iş varken 0,4 sn'de bir, yokken
 * hiç (yükleme yapan bileşen yüklemeden sonra sorguyu kendisi tazeler). */
export function useJobs() {
  return useQuery({
    queryKey: ["jobs"],
    queryFn: ({ signal }) => request<Job[]>("/jobs", { signal }),
    refetchInterval: (query) =>
      jobsActive(query.state.data) ? ACTIVE_JOB_POLL_MS : false,
  });
}
export function useModels() {
  return useList<Model>("models", 15000);
}
