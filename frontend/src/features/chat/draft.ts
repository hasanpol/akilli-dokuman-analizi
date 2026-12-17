import { create } from "zustand";
import { useList, type DocumentInfo } from "@/components/layout/sidebarData";

/**
 * Henüz kaydedilmemiş (taslak) sohbetin kapsamı. `null`: kullanıcı seçim yapmadı; sohbet
 * kütüphanedeki bütün hazır dokümanlarla açılır (F14.6). Eskiden boş başlıyordu: 53 belgeyi tek
 * tek işaretlemeyen kullanıcı, belgelere hiç bakmayan genel bir cevap alıyordu.
 */
export const useChatDraft = create<{
  scope: string[] | null;
  setScope: (ids: string[] | null) => void;
}>((set) => ({ scope: null, setScope: (scope) => set({ scope }) }));

export const readyIds = (documents: DocumentInfo[] | undefined) =>
  (documents ?? []).filter((d) => d.status === "ready").map((d) => d.id);

/** Taslak sohbetin bugünkü kapsamı: seçim yapıldıysa o, yoksa bütün hazır dokümanlar. */
export function useDraftScope(): string[] {
  const chosen = useChatDraft((s) => s.scope);
  const documents = useList<DocumentInfo>("documents");
  return chosen ?? readyIds(documents.data);
}
