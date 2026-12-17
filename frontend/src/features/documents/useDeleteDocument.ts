import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useLocation, useNavigate } from "react-router-dom";
import { request } from "@/lib/api";
import { useChatDraft } from "@/features/chat/draft";

/**
 * Doküman silme: kenar kütüphanesi ve Dokümanlar sayfası aynı yolu kullanır.
 * Sunucu dokümanı sohbet kapsamlarından ve yükleme geçmişinden de çıkarır; burada ayrıca
 * henüz kaydedilmemiş (taslak) sohbetin kapsamından çıkarılır. Silinen dokümanın ayrıntı
 * sayfası açıksa Dokümanlar listesine dönülür.
 */
export function useDeleteDocument() {
  const client = useQueryClient();
  const navigate = useNavigate();
  const { pathname } = useLocation();
  return useMutation({
    mutationFn: (id: string) =>
      request("/documents/" + encodeURIComponent(id), { method: "DELETE" }),
    onSuccess: async (_, id) => {
      const draft = useChatDraft.getState();
      if (draft.scope?.includes(id))
        draft.setScope(draft.scope.filter((x) => x !== id));
      if (pathname === "/documents/" + id) navigate("/documents");
      await client.invalidateQueries();
    },
  });
}
