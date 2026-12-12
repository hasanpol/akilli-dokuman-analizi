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

export function useList<T>(name: string, interval?: number) {
  return useQuery({
    queryKey: [name],
    queryFn: ({ signal }) => request<T[]>("/" + name, { signal }),
    refetchInterval: interval,
  });
}
export function useModels() {
  return useList<Model>("models", 15000);
}
