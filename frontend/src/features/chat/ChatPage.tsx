import { useQuery, useQueryClient } from "@tanstack/react-query";
import { request, json } from "@/lib/api";
import type { ConversationDetail } from "./types";
import { MessageView } from "./MessageView";
import { useEffect, useRef, type RefObject } from "react";
import { Copy, Info, MessagesSquare, RefreshCw } from "lucide-react";
import { EmptyChat, StreamSteps } from "./EmptyChat";
import { Banner } from "@/components/ui/Banner";
import { useNavigate } from "react-router-dom";
import { Composer } from "./Composer";
import { usePreferences } from "@/app/preferences";
import { readyIds, useChatDraft, useDraftScope } from "./draft";
import { DRAFT, useAutoScope } from "./autoScope";
import {
  useList,
  useModels,
  type Conversation,
  type DocumentInfo,
} from "@/components/layout/sidebarData";
import { useChatStream } from "./useChatStream";
import { useChatScroll } from "./useChatScroll";
import { notifyError } from "@/lib/notifyError";

export function ChatPage({
  id,
  scrollRef,
}: {
  id?: string;
  scrollRef: RefObject<HTMLElement | null>;
}) {
  const stream = useChatStream(id);
  const client = useQueryClient(),
    navigate = useNavigate();
  const prefs = usePreferences(),
    draftScope = useDraftScope();
  const current = useList<Conversation>("conversations").data?.find(
    (c) => c.id === id,
  );
  const scope = current?.scope ?? draftScope,
    model = current?.model_id ?? prefs.model;
  const models = useModels();
  const selected = models.data?.find((m) => m.id === model);
  async function update(body: object) {
    try {
      await request("/conversations/" + id, json("PATCH", body));
      await client.invalidateQueries({ queryKey: ["conversations"] });
    } catch (e) {
      notifyError(e as Error);
    }
  }
  const detail = useQuery({
    queryKey: ["conversation", id],
    enabled: !!id,
    queryFn: ({ signal }) =>
      request<ConversationDetail>("/conversations/" + encodeURIComponent(id!), {
        signal,
      }),
  });
  const messages = [...(detail.data?.messages ?? []), ...stream.pending];
  useEffect(() => {
    if (!id) return;
    const key = "ada-first-" + id;
    const text = sessionStorage.getItem(key);
    if (text) {
      sessionStorage.removeItem(key);
      void stream.send(text);
    }
  }, [id]);
  const documents = useList<DocumentInfo>("documents");
  const picker = useRef<(() => void) | null>(null);
  function changeScope(ids: string[]) {
    if (id) void update({ scope: ids });
    else useChatDraft.getState().setScope(ids);
  }
  async function ask(text: string) {
    if (id) {
      scroll.bottom();
      return stream.send(text, model, scope);
    }
    // Doküman listesi daha gelmeden soru sorulduysa beklenir: yoksa kapsam boş sanılır.
    const chosen =
      useChatDraft.getState().scope ??
      readyIds(documents.data ?? (await documents.refetch()).data);
    const c = await request<Conversation>(
      "/conversations",
      json("POST", { scope: chosen, model_id: model }),
    );
    // İşlenmesi süren, yazı kutusundan eklenmiş dosyalar yeni sohbete seçilsin.
    useAutoScope.getState().retarget(DRAFT, c.id);
    sessionStorage.setItem("ada-first-" + c.id, text);
    await client.invalidateQueries({ queryKey: ["conversations"] });
    navigate("/chat/" + c.id);
  }
  const scroll = useChatScroll(
    scrollRef,
    messages.map((m) => m.content).join(""),
  );
  return (
    <section className="chat-page">
      <h1 className="chat-title glass" title={detail.data?.title}>
        <MessagesSquare size={16} aria-hidden />
        <span>{detail.data?.title ?? "Sohbet"}</span>
      </h1>
      {detail.isLoading && <Banner>Sohbet yükleniyor…</Banner>}
      {detail.error && <Banner tone="error">{detail.error.message}</Banner>}
      {models.error && (
        <Banner tone="error">
          Backend bağlantısı kurulamadı. {models.error.message}
        </Banner>
      )}
      {selected?.state === "offline" && (
        <Banner tone="warning">
          {model === "bilge-9b"
            ? "BİLGE kapalı. İlk soruda başlatılacak."
            : "Ollama kapalı. Ollama uygulamasını başlat."}
        </Banner>
      )}
      {selected?.state === "loading" && (
        <Banner>{model === "bilge-9b" ? "BİLGE" : "Model"} yükleniyor…</Banner>
      )}
      {selected?.state === "missing" && (
        <Banner tone="warning">
          Seçili model kurulu değil. Başka bir model seç.
        </Banner>
      )}
      {!messages.length && !detail.isLoading && (
        <EmptyChat
          documents={documents.data}
          scope={scope}
          onScope={changeScope}
          onPick={() => picker.current?.()}
          onAsk={(text) => void ask(text).catch(notifyError)}
        />
      )}
      {messages.map((message, index) => (
        <MessageView
          key={message.id + ":" + index}
          message={message}
          modelName={models.data?.find((m) => m.id === message.model_id)?.label}
          streaming={
            stream.busy &&
            message.role === "assistant" &&
            message.id < 0 &&
            index === messages.length - 1
          }
        >
          {message.role === "assistant" && (
            <div className="message-actions">
              <button
                className="glass-btn glass-btn--sm glass-btn--ghost"
                onClick={() =>
                  void navigator.clipboard
                    .writeText(message.content)
                    .catch(notifyError)
                }
              >
                <Copy size={14} aria-hidden /> Kopyala
              </button>
              {index === messages.length - 1 && (
                <button
                  className="glass-btn glass-btn--sm glass-btn--ghost"
                  disabled={stream.busy}
                  onClick={() => {
                    const question = messages
                      .slice(0, index)
                      .findLast((m) => m.role === "user");
                    if (question) void stream.send(question.content);
                  }}
                >
                  <RefreshCw size={14} aria-hidden /> Yeniden üret
                </button>
              )}
            </div>
          )}
        </MessageView>
      ))}
      <StreamSteps stage={stream.stage} />
      <p role="status" aria-live="polite" className="stream-status">
        {stream.status}
      </p>
      {stream.error && <Banner tone="error">{stream.error}</Banner>}
      {scroll.away && (
        <button
          className="to-bottom glass-btn glass-btn--sm"
          onClick={scroll.bottom}
        >
          ↓ En sona git
        </button>
      )}
      {/* Uyarı yazı kutusunun hemen üstünde ve onunla birlikte ekranın altına yapışık:
          sohbet uzasa da her zaman görünür. */}
      <div className="composer-dock">
        <p className="ai-disclaimer" role="note">
          <Info size={13} aria-hidden />
          Bu bir yapay zekâdır, hata yapabilir. Önemli bilgileri kaynaklarından
          kontrol et.
        </p>
        <Composer
          busy={stream.busy}
          scope={scope}
          model={model}
          conversationId={id}
          stop={stream.stop}
          onScope={changeScope}
          pickerRef={picker}
          send={ask}
        />
      </div>
    </section>
  );
}
