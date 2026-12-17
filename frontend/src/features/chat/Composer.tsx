import {
  useEffect,
  useLayoutEffect,
  useRef,
  useState,
  type MutableRefObject,
} from "react";
import { useQueryClient } from "@tanstack/react-query";
import {
  ArrowUp,
  Layers,
  UploadCloud,
  X,
  MessageSquareQuote,
  Paperclip,
  Square,
} from "lucide-react";
import { Surface } from "@/components/ui/Glass";
import {
  useJobs,
  useList,
  type DocumentInfo,
  type Job,
} from "@/components/layout/sidebarData";
import { request } from "@/lib/api";
import { notifyError } from "@/lib/notifyError";
import { ACCEPT, kindInfo } from "@/lib/formats";
import { usePreferences } from "@/app/preferences";
import { DRAFT, useAutoScope } from "./autoScope";

/** Bundan çok doküman seçiliyse çipler tek çipte toplanır. */
const MAX_CHIPS = 4;

/** Sohbetin altındaki yazı kutusu. Model seçimi kenar menüsündedir (K-27). */
export function Composer({
  busy,
  send,
  stop,
  scope,
  model,
  onScope,
  conversationId,
  pickerRef,
}: {
  busy: boolean;
  send: (text: string) => Promise<void | boolean>;
  stop: () => void;
  scope: string[];
  model: string;
  onScope: (ids: string[]) => void;
  /** Açık sohbet; yoksa henüz oluşmamış (taslak) sohbet. Otomatik seçimin hedefi. */
  conversationId?: string;
  /** Boş sohbet ekranındaki "Dosya seç" düğmesi bu kutunun dosya penceresini açar. */
  pickerRef?: MutableRefObject<(() => void) | null>;
}) {
  const [text, setText] = useState("");
  const [uploading, setUploading] = useState(false);
  const [dragging, setDragging] = useState(false);
  const input = useRef<HTMLInputElement>(null);
  const area = useRef<HTMLTextAreaElement>(null);
  const submitting = useRef(false);
  const client = useQueryClient();
  const documents = useList<DocumentInfo>("documents");
  const jobs = useJobs();
  const target = conversationId ?? DRAFT;
  const pending = useAutoScope((s) => s.pending);
  // Buradan yüklenen dosyanın işi bitince doküman bu sohbetin kapsamına eklenir. Aynı dosya
  // zaten kütüphanedeyse (DOCUMENT_EXISTS) var olan doküman seçilir.
  useEffect(() => {
    const mine = pending.filter((p) => p.target === target);
    if (!mine.length || !jobs.data) return;
    const finished = jobs.data.filter(
      (j) =>
        mine.some((p) => p.job === j.id) &&
        (j.status === "done" || j.status === "failed"),
    );
    if (!finished.length) return;
    useAutoScope.getState().remove(finished.map((j) => j.id));
    const add = finished
      .filter((j) => j.status === "done" || j.error_code === "DOCUMENT_EXISTS")
      .map((j) => j.document_id)
      .filter((id): id is string => !!id && !scope.includes(id));
    if (add.length) onScope([...scope, ...new Set(add)]);
  }, [jobs.data, pending, target, scope, onScope]);
  // Kutu, yazı uzadıkça büyür (CSS'teki max-height'a kadar).
  useLayoutEffect(() => {
    const el = area.current;
    if (!el) return;
    el.style.height = "auto";
    el.style.height = el.scrollHeight + "px";
  }, [text]);
  async function upload(files: File[]) {
    if (!files.length) return;
    setUploading(true);
    try {
      const body = new FormData();
      files.forEach((f) => body.append("files", f));
      const submitted = await request<Job[]>("/documents", {
        method: "POST",
        body,
      });
      useAutoScope.getState().add(
        submitted.map((j) => j.id),
        target,
      );
      await client.invalidateQueries({ queryKey: ["jobs"] });
    } catch (e) {
      notifyError(e as Error);
    } finally {
      setUploading(false);
    }
  }
  // Pencerenin her yerine dosya bırakılabilir (F12.4): sohbet ekranı açıkken bırakılan dosya
  // buradan yüklenmiş gibi işlenir ve bitince bu sohbetin kapsamına eklenir.
  const uploadRef = useRef(upload);
  uploadRef.current = upload;
  useEffect(() => {
    if (pickerRef) pickerRef.current = () => input.current?.click();
    let depth = 0;
    const hasFiles = (e: DragEvent) =>
      !!e.dataTransfer && Array.from(e.dataTransfer.types).includes("Files");
    const enter = (e: DragEvent) => {
      if (!hasFiles(e)) return;
      depth += 1;
      setDragging(true);
    };
    const leave = (e: DragEvent) => {
      if (!hasFiles(e)) return;
      depth = Math.max(0, depth - 1);
      if (!depth) setDragging(false);
    };
    const over = (e: DragEvent) => {
      if (hasFiles(e)) e.preventDefault();
    };
    const drop = (e: DragEvent) => {
      if (!hasFiles(e)) return;
      e.preventDefault();
      depth = 0;
      setDragging(false);
      void uploadRef.current(Array.from(e.dataTransfer?.files ?? []));
    };
    window.addEventListener("dragenter", enter);
    window.addEventListener("dragleave", leave);
    window.addEventListener("dragover", over);
    window.addEventListener("drop", drop);
    return () => {
      if (pickerRef) pickerRef.current = null;
      window.removeEventListener("dragenter", enter);
      window.removeEventListener("dragleave", leave);
      window.removeEventListener("dragover", over);
      window.removeEventListener("drop", drop);
    };
  }, [pickerRef]);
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
  const selected = (documents.data ?? []).filter((d) => scope.includes(d.id));
  const ready = (documents.data ?? []).filter((d) => d.status === "ready");
  const running = jobs.data?.filter(
    (j) => j.status === "running" || j.status === "queued",
  );
  return (
    <Surface className="composer rounded-[24px]">
      {dragging && (
        <div className="drop-overlay" role="status">
          <UploadCloud size={36} aria-hidden />
          Bırak, yükleyip bu sohbete ekleyelim
        </div>
      )}
      <form
        onSubmit={(e) => {
          e.preventDefault();
          void submit();
        }}
      >
        {/* Kapsam tek yerde (F12.3): seçili dokümanlar yazı kutusunun üstünde çip olarak
            durur, × ile çıkarılır. Kapsam boşken sohbetin ne olduğu açıkça yazılır. */}
        <div className="scope-chips" role="group" aria-label="Sohbet kapsamı">
          {selected.length > MAX_CHIPS ? (
            <span className="scope-chip">
              <Layers size={13} aria-hidden />
              <span className="scope-chip__name">
                {selected.length === ready.length
                  ? `Bütün dokümanlar (${ready.length})`
                  : `${selected.length} doküman`}
              </span>
              <button
                type="button"
                disabled={busy}
                aria-label="Bütün dokümanları kapsamdan çıkar"
                onClick={() => onScope([])}
              >
                <X size={12} aria-hidden />
              </button>
            </span>
          ) : (
            selected.map((d) => {
              const { icon: Icon } = kindInfo(d.kind);
              return (
                <span key={d.id} className="scope-chip" title={d.filename}>
                  <Icon size={13} aria-hidden />
                  <span className="scope-chip__name">{d.filename}</span>
                  <button
                    type="button"
                    disabled={busy}
                    aria-label={d.filename + " kapsamdan çıkar"}
                    onClick={() => onScope(scope.filter((id) => id !== d.id))}
                  >
                    <X size={12} aria-hidden />
                  </button>
                </span>
              );
            })
          )}
          {!scope.length && (
            <span className="scope-empty">
              Genel sohbet: doküman seçili değil, cevap dokümanlara dayanmaz.
            </span>
          )}
          <details className="scope-toggle">
            <summary className="glass-btn glass-btn--sm glass-btn--ghost">
              <Layers size={15} aria-hidden />
              {scope.length ? "Doküman ekle" : "Doküman seç"}
            </summary>
            <div className="scope-options glass">
              {!documents.data?.length && (
                <p className="quiet">Henüz doküman yok.</p>
              )}
              {ready.length > 1 && (
                <div className="scope-bulk">
                  <button
                    type="button"
                    className="glass-btn glass-btn--sm glass-btn--ghost"
                    disabled={busy || selected.length === ready.length}
                    onClick={() => onScope(ready.map((d) => d.id))}
                  >
                    Hepsini seç
                  </button>
                  <button
                    type="button"
                    className="glass-btn glass-btn--sm glass-btn--ghost"
                    disabled={busy || !scope.length}
                    onClick={() => onScope([])}
                  >
                    Temizle
                  </button>
                </div>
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
          </div>
          <div className="tools-group">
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

/** Cevap modu (F10.5), segmentli kontrol (F12.7): "Kaynağa sadık" yalnız kaynaktaki bilgiyi
 * verir; "Yorumlu" aynı kaynaklı cevabın altına ayrı bir "Değerlendirme" bölümü ekler.
 * Genel sohbette anlamı yok. */
function ModeToggle({ disabled }: { disabled: boolean }) {
  const mode = usePreferences((s) => s.mode);
  const setMode = usePreferences((s) => s.setMode);
  const options = [
    {
      value: "strict",
      label: "Kaynağa sadık",
      title: "Yalnız dokümandaki bilgi",
    },
    {
      value: "analysis",
      label: "Yorumlu",
      title:
        "Kaynaklı cevap ve altında değerlendirme (en güvenilir sonuç 8B ile)",
    },
  ] as const;
  return (
    <div
      className="segmented"
      role="radiogroup"
      aria-label="Cevap modu"
      aria-disabled={disabled || undefined}
    >
      <MessageSquareQuote size={14} aria-hidden />
      {options.map((o, i) => (
        <button
          key={o.value}
          type="button"
          role="radio"
          aria-checked={mode === o.value}
          // Radyo grubu deseni: grupta tek sekme durağı, seçenekler arasında ok tuşları.
          tabIndex={mode === o.value ? 0 : -1}
          disabled={disabled}
          title={o.title}
          onClick={() => setMode(o.value)}
          onKeyDown={(e) => {
            const step =
              e.key === "ArrowRight" || e.key === "ArrowDown"
                ? 1
                : e.key === "ArrowLeft" || e.key === "ArrowUp"
                  ? -1
                  : 0;
            if (!step) return;
            e.preventDefault();
            const next = options[(i + step + options.length) % options.length];
            setMode(next.value);
            const buttons =
              e.currentTarget.parentElement?.querySelectorAll<HTMLButtonElement>(
                '[role="radio"]',
              );
            buttons?.[options.indexOf(next)]?.focus();
          }}
        >
          {o.label}
        </button>
      ))}
    </div>
  );
}
