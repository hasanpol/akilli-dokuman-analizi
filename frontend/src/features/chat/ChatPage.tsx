import { useQuery, useQueryClient } from "@tanstack/react-query";
import { request, json } from "@/lib/api";
import type { ConversationDetail } from "./types";
import { MessageView } from "./MessageView";
import { useEffect, type RefObject } from "react";
import { Copy, Info, MessagesSquare, RefreshCw } from "lucide-react";
import { AnalysisMark } from "@/components/ui/AnalysisMark";
import { useNavigate } from "react-router-dom";
import { Composer } from "./Composer";
import { usePreferences } from "@/app/preferences";
import { useChatDraft } from "./draft";
import { DRAFT, useAutoScope } from "./autoScope";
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
      <h1 className="chat-title glass" title={detail.data?.title}>
        <MessagesSquare size={16} aria-hidden />
        <span>{detail.data?.title ?? "Sohbet"}</span>
      </h1>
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
          {/* Cam küre içinde analiz işareti: yavaşça süzülür, çevresinde yeşil bir hale
              nefes alır (hareket azaltmada durağan). Yalnız CSS; WebGL cam kullanılmaz. */}
          <div className="hero-orb" aria-hidden>
            <span className="hero-orb__halo" />
            <span className="hero-orb__glass">
              <AnalysisMark size={46} />
            </span>
          </div>
          <h2 className="hero-title">
            Dokümanların hakkında{" "}
            <span className="hero-title__accent">ne öğrenmek istersin?</span>
          </h2>
        </div>
      )}
      {messages.map((message, index) => (
        <MessageView
          key={message.id + ":" + index}
          message={message}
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
      <p role="status" aria-live="polite">
        {stream.status}
      </p>
      {stream.error && <p role="alert">{stream.error}</p>}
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
          onScope={(ids) => {
            if (id) void update({ scope: ids });
            else draft.setScope(ids);
          }}
          send={async (text) => {
            if (id) {
              scroll.bottom();
              return stream.send(text, model, scope);
            } else {
              try {
                const c = await request<Conversation>(
                  "/conversations",
                  json("POST", { scope, model_id: model }),
                );
                // İşlenmesi süren, yazı kutusundan eklenmiş dosyalar yeni sohbete seçilsin.
                useAutoScope.getState().retarget(DRAFT, c.id);
                sessionStorage.setItem("ada-first-" + c.id, text);
                await client.invalidateQueries({ queryKey: ["conversations"] });
                navigate("/chat/" + c.id);
              } catch (e) {
                throw e;
              }
            }
          }}
        />
      </div>
    </section>
  );
}
