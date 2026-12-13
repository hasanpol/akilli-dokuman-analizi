import { useEffect, useRef, useState } from "react";
import { ChevronLeft, ChevronRight, ExternalLink, X } from "lucide-react";
import { pdfObjectUrl } from "@/lib/pdf";
import { useSourceViewer } from "./viewerStore";

/**
 * Sağdan açılan kaynak paneli (F12.1). PDF tarayıcının kendi görüntüleyicisiyle bir çerçevede,
 * "#page=N" ile doğru sayfada açılır. Parçanın sayfa üstünde boyanması pdf.js gerektirirdi
 * (~400 KB); onun yerine modele giden parça panelin üstünde alıntı kutusunda durur (PLAN K-39).
 * `Esc` paneli kapatır; ← → kaynaklar arasında geçer.
 */
export function SourceViewer() {
  const { sources, index, select, close } = useSourceViewer();
  const source = sources[index];
  const [url, setUrl] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const closeButton = useRef<HTMLButtonElement>(null);
  const documentId = source?.document_id;

  useEffect(() => {
    if (!documentId) return;
    let live = true;
    setUrl(null);
    setError(null);
    pdfObjectUrl(documentId)
      .then((u) => live && setUrl(u))
      .catch((e: Error) => live && setError(e.message));
    return () => {
      live = false;
    };
  }, [documentId]);

  useEffect(() => {
    if (!source) return;
    closeButton.current?.focus();
    function onKey(event: KeyboardEvent) {
      if (event.key === "Escape") close();
      const typing = (event.target as HTMLElement | null)?.closest?.(
        "input, textarea, [contenteditable='true']",
      );
      if (typing) return;
      if (event.key === "ArrowRight")
        select(useSourceViewer.getState().index + 1);
      if (event.key === "ArrowLeft")
        select(useSourceViewer.getState().index - 1);
    }
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [!!source]);

  if (!source) return null;
  const target = url ? url + "#page=" + source.page : null;
  return (
    <aside
      className="source-viewer glass-panel"
      role="dialog"
      aria-modal="false"
      aria-label={"Kaynak: " + source.filename + ", sayfa " + source.page}
    >
      <header className="source-viewer__head">
        <div className="source-viewer__title">
          <strong title={source.filename}>{source.filename}</strong>
          <span>Sayfa {source.page}</span>
        </div>
        <button
          ref={closeButton}
          className="glass-btn glass-btn--sm glass-btn--ghost"
          onClick={close}
          aria-label="Kaynak panelini kapat"
          title="Kapat (Esc)"
        >
          <X size={16} aria-hidden />
        </button>
      </header>
      {sources.length > 1 && (
        <nav className="source-viewer__nav" aria-label="Kaynaklar">
          <button
            className="glass-btn glass-btn--sm glass-btn--ghost"
            onClick={() => select(index - 1)}
            disabled={index === 0}
            aria-label="Önceki kaynak"
          >
            <ChevronLeft size={15} aria-hidden />
          </button>
          {sources.map((s, i) => (
            <button
              key={s.n + ":" + i}
              className="source-viewer__chip"
              aria-current={i === index || undefined}
              onClick={() => select(i)}
              title={s.filename + " · s. " + s.page}
            >
              [{s.n}]
            </button>
          ))}
          <button
            className="glass-btn glass-btn--sm glass-btn--ghost"
            onClick={() => select(index + 1)}
            disabled={index === sources.length - 1}
            aria-label="Sonraki kaynak"
          >
            <ChevronRight size={15} aria-hidden />
          </button>
        </nav>
      )}
      {source.text && (
        <blockquote className="source-viewer__quote">
          <span className="source-viewer__label">Modele giden parça</span>
          {source.text}
        </blockquote>
      )}
      <div className="source-viewer__frame">
        {error ? (
          <p role="alert">Önizleme açılamadı. {error}</p>
        ) : target ? (
          <iframe
            key={target}
            src={target}
            title={source.filename + ", sayfa " + source.page}
          />
        ) : (
          <p role="status">Önizleme yükleniyor…</p>
        )}
      </div>
      {target && (
        <a
          className="source-viewer__external"
          href={target}
          target="_blank"
          rel="noreferrer"
        >
          <ExternalLink size={13} aria-hidden /> Yeni sekmede aç
        </a>
      )}
    </aside>
  );
}
