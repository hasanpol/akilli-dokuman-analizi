import { useState } from "react";
import { Link } from "react-router-dom";
import { MessageSquarePlus, ScanText, Sparkles, Trash2 } from "lucide-react";
import type { DocumentInfo } from "@/components/layout/sidebarData";
import { kindInfo, sizeText } from "@/lib/formats";

/**
 * Doküman kartı (F12.5): ilk sayfanın küçük resmi, biçim, boyut, analiz durumu rozeti
 * (F11.5 önden analiz) ve birincil eylem "Sohbete başla".
 */
export function DocumentCard({
  doc,
  onChat,
  onDelete,
}: {
  doc: DocumentInfo;
  onChat: () => void;
  onDelete: () => void;
}) {
  const { icon: Icon, label } = kindInfo(doc.kind);
  const [thumb, setThumb] = useState(true);
  const state = doc.analysis_state;
  return (
    <article className="document-card glass-panel glass-panel--hover">
      <Link
        to={"/documents/" + doc.id}
        className="document-card__thumb"
        aria-label={doc.filename + " ayrıntıları"}
      >
        {thumb ? (
          <img
            src={"/api/documents/" + encodeURIComponent(doc.id) + "/thumbnail"}
            alt=""
            loading="lazy"
            onError={() => setThumb(false)}
          />
        ) : (
          <Icon size={36} aria-hidden />
        )}
        {state === "ready" && (
          <span className="analysis-badge" data-state="ready">
            <Sparkles size={12} aria-hidden /> Analiz hazır
          </span>
        )}
        {(state === "queued" || state === "running") && (
          <span className="analysis-badge" data-state="running">
            Analiz hazırlanıyor…
          </span>
        )}
      </Link>
      <div className="document-card__body">
        <Link
          to={"/documents/" + doc.id}
          className="document-card__name"
          title={doc.filename}
        >
          <Icon size={15} aria-hidden />
          <span>{doc.filename}</span>
        </Link>
        <p className="muted">
          {label} · {sizeText(doc)} · {doc.chunk_count} parça
          {doc.ocr_pages > 0 && (
            <ScanText
              size={13}
              aria-label="Metin tanıma ile okundu"
              className="inline-icon"
            />
          )}
        </p>
        {doc.stale && <p className="muted">İndeks güncellemesi gerekli</p>}
      </div>
      <div className="document-card__actions">
        <button
          type="button"
          className="glass-btn glass-btn--sm glass-btn--primary"
          onClick={onChat}
        >
          <MessageSquarePlus size={15} aria-hidden /> Sohbete başla
        </button>
        <button
          type="button"
          className="glass-btn glass-btn--sm glass-btn--ghost"
          aria-label={doc.filename + " dokümanını sil"}
          onClick={onDelete}
        >
          <Trash2 size={15} aria-hidden />
        </button>
      </div>
    </article>
  );
}
