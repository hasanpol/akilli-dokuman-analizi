import { useEffect, useLayoutEffect, useRef, useState } from "react";
import { useQueryClient } from "@tanstack/react-query";
import {
  ArrowUp,
  Layers,
  MessageSquareQuote,
  Paperclip,
  Square,
} from "lucide-react";
import { Surface } from "@/components/ui/Glass";
import {
  useList,
  type DocumentInfo,
  type Job,
} from "@/components/layout/sidebarData";
import { request } from "@/lib/api";
import { notifyError } from "@/lib/notifyError";
import { ACCEPT } from "@/lib/formats";
import { usePreferences } from "@/app/preferences";

/** Sohbetin altındaki yazı kutusu. Model seçimi kenar menüsündedir (K-27). */
export function Composer({
  busy,
  send,
  stop,
  scope,
  model,
  onScope,
  prefill,
}: {
  busy: boolean;
  send: (text: string) => Promise<void | boolean>;
  stop: () => void;
  scope: string[];
  model: string;
  onScope: (ids: string[]) => void;
  /** Örnek soru çipine basılınca kutuya yazılacak metin. */
  prefill?: { text: string; at: number };
}) {
  const [text, setText] = useState("");
  const [uploading, setUploading] = useState(false);
  const input = useRef<HTMLInputElement>(null);
  const area = useRef<HTMLTextAreaElement>(null);
  const submitting = useRef(false);
  const client = useQueryClient();
  const documents = useList<DocumentInfo>("documents");
  const jobs = useList<Job>("jobs", 3000);
  // Kutu, yazı uzadıkça büyür (CSS'teki max-height'a kadar).
  useLayoutEffect(() => {
    const el = area.current;
    if (!el) return;
    el.style.height = "auto";
    el.style.height = el.scrollHeight + "px";
  }, [text]);
  useEffect(() => {
    if (!prefill) return;
    setText(prefill.text);
    area.current?.focus();
  }, [prefill]);
  async function upload(files: File[]) {
    if (!files.length) return;
    setUploading(true);
    try {
      const body = new FormData();
      files.forEach((f) => body.append("files", f));
      await request("/documents", { method: "POST", body });
      await client.invalidateQueries({ queryKey: ["jobs"] });
    } catch (e) {
      notifyError(e as Error);
    } finally {
      setUploading(false);
    }
  }
  async function submit() {
    if (!text.trim() || busy || submitting.current) return;
    const content = text.trim();
    submitting.current = true;
    try {
      if ((await send(content)) === false) return;
      setText((current) => (current.trim() === content ? "" : current));
    } catch (error) {
      notifyError(error as Error);
    } finally {
      submitting.current = false;
    }
  }
  const running = jobs.data?.filter(
    (j) => j.status === "running" || j.status === "queued",
  );
  return (
    <Surface
      className="composer rounded-[24px]"
      onDragOver={(e) => e.preventDefault()}
      onDrop={(e) => {
        e.preventDefault();
        void upload(Array.from(e.dataTransfer.files));
      }}
    >
      <form
        onSubmit={(e) => {
          e.preventDefault();
          void submit();
        }}
      >
        <textarea
          ref={area}
          rows={1}
          aria-label="Sorunu yaz"
          placeholder="Dokümanların hakkında sor…"
          maxLength={4000}
          value={text}
          onChange={(e) => setText(e.target.value)}
          onKeyDown={(e) => {
            if (
              e.key === "Enter" &&
              !e.shiftKey &&
              !e.nativeEvent.isComposing
            ) {
              e.preventDefault();
              void submit();
            }
          }}
        />
        <div className="composer-tools">
          <div className="tools-group">
            <input
              hidden
              ref={input}
              type="file"
              accept={ACCEPT}
              multiple
              onChange={(e) => {
                void upload(Array.from(e.target.files ?? []));
                e.target.value = "";
              }}
            />
            <button
              type="button"
              className="glass-btn glass-btn--sm glass-btn--ghost"
              disabled={uploading}
              onClick={() => input.current?.click()}
            >
              <Paperclip size={15} aria-hidden /> Dosya ekle
            </button>
            <ModeToggle disabled={busy || !scope.length} />
            <details className="scope-toggle">
              <summary className="glass-btn glass-btn--sm glass-btn--ghost">
                <Layers size={15} aria-hidden />
                {scope.length
                  ? scope.length + " doküman içinde"
                  : "Genel sohbet"}
              </summary>
              <div className="scope-options glass">
                {!documents.data?.length && (
                  <p className="quiet">Henüz doküman yok.</p>
                )}
                {documents.data?.map((d) => (
                  <label key={d.id} className="glass-chip">
                    <input
                      type="checkbox"
                      disabled={busy}
                      checked={scope.includes(d.id)}
                      onChange={(e) =>
                        onScope(
                          e.target.checked
                            ? [...scope, d.id]
                            : scope.filter((id) => id !== d.id),
                        )
                      }
                    />
                    {d.filename}
                  </label>
                ))}
              </div>
            </details>
          </div>
          <div className="tools-group">
            <span className="composer-hint" aria-hidden>
              Enter gönder · Shift+Enter yeni satır
            </span>
            {busy ? (
              <button
                type="button"
                className="glass-btn glass-btn--sm glass-btn--danger"
                onClick={stop}
              >
                <Square size={13} aria-hidden /> Durdur
              </button>
            ) : (
              <button
                className="glass-btn glass-btn--sm glass-btn--primary"
                disabled={!text.trim()}
              >
                Gönder <ArrowUp size={15} aria-hidden />
              </button>
            )}
          </div>
        </div>
        {(model === "bilge-9b" || uploading || !!running?.length) && (
          <div className="composer-status">
            {model === "bilge-9b" && (
              <p>
                Bilge ile geliştirilmiştir ·{" "}
                <a
                  href="https://bilge.gov.tr/license"
                  target="_blank"
                  rel="noreferrer"
                >
                  Lisans
                </a>
              </p>
            )}
            {uploading && <p role="status">Dosya yükleniyor…</p>}
            {running?.map((j) => (
              <div key={j.id} role="status">
                {j.filename} · {j.message}
                <progress
                  className="glass-progress"
                  aria-label={j.filename}
                  value={j.progress}
                  max={1}
                />
              </div>
            ))}
          </div>
        )}
      </form>
    </Surface>
  );
}

/** Cevap modu (F10.5): "Kaynağa sadık" yalnız kaynaktaki bilgiyi verir; "Yorumlu" aynı
 * kaynaklı cevabın altına ayrı bir "Değerlendirme" bölümü ekler. Genel sohbette anlamı yok. */
function ModeToggle({ disabled }: { disabled: boolean }) {
  const mode = usePreferences((s) => s.mode);
  const setMode = usePreferences((s) => s.setMode);
  const analysis = mode === "analysis";
  return (
    <button
      type="button"
      className="glass-btn glass-btn--sm glass-btn--ghost"
      aria-pressed={analysis}
      disabled={disabled}
      title={
        analysis
          ? "Yorumlu: kaynaklı cevap ve altında değerlendirme (en güvenilir sonuç 8B ile)"
          : "Kaynağa sadık: yalnız dokümandaki bilgi"
      }
      onClick={() => setMode(analysis ? "strict" : "analysis")}
    >
      <MessageSquareQuote size={15} aria-hidden />
      {analysis ? "Yorumlu" : "Kaynağa sadık"}
    </button>
  );
}
