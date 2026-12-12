import { useQuery, useQueryClient } from "@tanstack/react-query";
import { request, json } from "@/lib/api";
import type { ConversationDetail } from "./types";
import { MessageView } from "./MessageView";
import { useEffect, type RefObject } from "react";
import { useNavigate } from "react-router-dom";
import { Composer } from "./Composer";
import { usePreferences } from "@/app/preferences";
import { useChatDraft } from "./draft";
import {
  useList,
  useModels,
  type Conversation,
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
    draft = useChatDraft();
  const current = useList<Conversation>("conversations").data?.find(
    (c) => c.id === id,
  );
  const scope = current?.scope ?? draft.scope,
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
  const scroll = useChatScroll(
    scrollRef,
    messages.map((m) => m.content).join(""),
  );
  return (
    <section className="chat-page">
      <h1 className="chat-title">{detail.data?.title ?? "Sohbet"}</h1>
      {detail.isLoading && <p role="status">Sohbet yükleniyor…</p>}
      {detail.error && <p role="alert">{detail.error.message}</p>}
      {models.error && (
        <p role="alert">
          Backend bağlantısı kurulamadı. {models.error.message}
        </p>
      )}
      {selected?.state === "offline" && (
        <p role="status">
          {model === "bilge-9b"
            ? "BİLGE kapalı. İlk soruda başlatılacak."
            : "Ollama kapalı. Ollama uygulamasını başlat."}
        </p>
      )}
      {selected?.state === "loading" && (
        <p role="status">
          {model === "bilge-9b" ? "BİLGE" : "Model"} yükleniyor…
        </p>
      )}
      {selected?.state === "missing" && (
        <p role="status">Seçili model kurulu değil. Başka bir model seç.</p>
      )}
      {!messages.length && !detail.isLoading && (
        <div className="chat-empty">
          <h2>Dokümanların hakkında ne öğrenmek istersin?</h2>
          <p>PDF ekle, kapsamını seç ve bir soru yaz.</p>
          <p>
            Örnek sorular · “Embedding nedir?” · “İşverenin yükümlülükleri
            neler?”
          </p>
        </div>
      )}
      {messages.map((message, index) => (
        <MessageView key={message.id + ":" + index} message={message}>
          {message.role === "assistant" && (
            <div className="message-actions">
              <button
                onClick={() =>
                  void navigator.clipboard
                    .writeText(message.content)
                    .catch(notifyError)
                }
              >
                Kopyala
              </button>
              {index === messages.length - 1 && (
                <button
                  disabled={stream.busy}
                  onClick={() => {
                    const question = messages
                      .slice(0, index)
                      .findLast((m) => m.role === "user");
                    if (question) void stream.send(question.content);
                  }}
                >
                  Yeniden üret
                </button>
              )}
            </div>
          )}
        </MessageView>
      ))}
      <p role="status" aria-live="polite">
        {stream.status}
      </p>
      {stream.error && <p role="alert">{stream.error}</p>}
      {scroll.away && (
        <button className="to-bottom" onClick={scroll.bottom}>
          ↓ En sona git
        </button>
      )}
      <Composer
        busy={stream.busy}
        scope={scope}
        model={model}
        stop={stream.stop}
        onScope={(ids) => {
          if (id) void update({ scope: ids });
          else draft.setScope(ids);
        }}
        onModel={(value) => {
          if (id) void update({ model_id: value });
          else prefs.setModel(value);
        }}
        send={async (text) => {
          if (id) {
            scroll.bottom();
            await stream.send(text, model, scope);
          } else {
            try {
              const c = await request<Conversation>(
                "/conversations",
                json("POST", { scope, model_id: model }),
              );
              sessionStorage.setItem("ada-first-" + c.id, text);
              await client.invalidateQueries({ queryKey: ["conversations"] });
              navigate("/chat/" + c.id);
            } catch (e) {
              notifyError(e as Error);
            }
          }
        }}
      />
    </section>
  );
}
