import { Link } from "react-router-dom";
import type { ChatMessage } from "./types";
import { viewerLinkHandler } from "@/features/sources/viewerStore";
import { kindInfo } from "@/lib/formats";

/** Dosya adının uzantısından biçim (kart simgesi için). */
export function kindOf(filename: string): string {
  const ext = filename.toLowerCase().split(".").pop() ?? "";
  if (["docx", "doc", "odt", "rtf"].includes(ext)) return "docx";
  if (["pptx", "ppt", "odp"].includes(ext)) return "pptx";
  if (["xlsx", "xlsm", "xls", "ods"].includes(ext)) return "xlsx";
  if (["png", "jpg", "jpeg", "tif", "tiff", "bmp", "gif", "webp"].includes(ext))
    return "image";
  if (["txt", "md", "markdown"].includes(ext)) return "text";
  if (["html", "htm"].includes(ext)) return "html";
  if (ext === "csv") return "csv";
  return "pdf";
}

function seconds(ms: unknown): string | null {
  return typeof ms === "number" && ms > 0
    ? (ms / 1000).toLocaleString("tr-TR", { maximumFractionDigits: 1 }) + " sn"
    : null;
}

/**
 * Kanıt şeridi (F12.2): cevabın nasıl üretildiği tek satırda: model · kaynak sayısı ·
 * ilk token · toplam süre. Değerler sunucunun kaydettiği `metrics`'ten gelir.
 */
export function EvidenceStrip({
  message,
  modelName,
}: {
  message: ChatMessage;
  modelName?: string;
}) {
  const metrics = message.metrics as Record<string, unknown>;
  const parts = [
    modelName ?? message.model_id,
    message.sources.length ? message.sources.length + " kaynak" : null,
    seconds(metrics.ttft_ms) && "ilk token " + seconds(metrics.ttft_ms),
    seconds(metrics.total_ms) && "toplam " + seconds(metrics.total_ms),
  ].filter(Boolean);
  if (parts.length < 2) return null;
  return (
    <p className="evidence-strip" aria-label="Cevabın kanıt özeti">
      {parts.map((part, i) => (
        <span key={i}>{part}</span>
      ))}
    </p>
  );
}

/**
 * Kaynak kartları (F12.2): cevabın altında varsayılan olarak görünür. Biçim simgesi, dosya,
 * sayfa, iki satır alıntı ve skor çubuğu (bu cevabın en yüksek skoruna göre). Karta tıklamak
 * kaynak panelini açar. Metindeki `[n]` ile n. kart karşılıklı parlar (`active`).
 */
export function SourcesPanel({
  message,
  active,
  onActive,
}: {
  message: ChatMessage;
  active?: number | null;
  onActive?: (n: number | null) => void;
}) {
  if (!message.sources.length) return null;
  if (message.prompt_version?.startsWith("doc_report"))
    return (
      <details className="sources-panel">
        <summary>Analiz edilen dokümanlar ({message.sources.length})</summary>
        <p>
          Bu cevap birkaç parçadan değil, dokümanın tamamından çıkarıldı. Sayfa
          atıfları (s. N) biçimindedir.
        </p>
        {message.sources.map((source) => (
          <section key={source.n}>
            <h3>{source.filename}</h3>
            <Link to={"/documents/" + source.document_id + "?tab=analysis"}>
              Analizi doküman sayfasında aç
            </Link>
          </section>
        ))}
      </details>
    );
  const top = Math.max(...message.sources.map((s) => s.score ?? 0), 0);
  return (
    <section className="source-cards" aria-label="Kaynaklar">
      <ul>
        {message.sources.map((source, index) => {
          const { icon: Icon, label } = kindInfo(kindOf(source.filename));
          const ratio = top > 0 && source.score ? source.score / top : null;
          return (
            <li key={source.n}>
              <a
                className="source-card"
                data-active={active === source.n || undefined}
                href={
                  "/api/documents/" +
                  encodeURIComponent(source.document_id) +
                  "/file#page=" +
                  source.page
                }
                target="_blank"
                rel="noreferrer"
                onClick={viewerLinkHandler(message.sources, index)}
                onMouseEnter={() => onActive?.(source.n)}
                onMouseLeave={() => onActive?.(null)}
                onFocus={() => onActive?.(source.n)}
                onBlur={() => onActive?.(null)}
                aria-label={`Kaynak ${source.n}: ${source.filename}, sayfa ${source.page}`}
              >
                <span className="source-card__head">
                  <span className="source-card__n">[{source.n}]</span>
                  <Icon size={14} aria-label={label} />
                  <span className="source-card__file" title={source.filename}>
                    {source.filename}
                  </span>
                  <span className="source-card__page">s. {source.page}</span>
                </span>
                <span className="source-card__quote">{source.text}</span>
                {ratio !== null && (
                  <span
                    className="source-card__score"
                    title={
                      "Skor " +
                      source.score!.toLocaleString("tr-TR", {
                        maximumFractionDigits: 4,
                      })
                    }
                  >
                    <i style={{ width: Math.round(ratio * 100) + "%" }} />
                  </span>
                )}
              </a>
            </li>
          );
        })}
      </ul>
      <details className="sources-panel">
        <summary>Arama ayrıntısı</summary>
        <p>Arama metni · {message.search_query || "Kayıtlı değil"}</p>
      </details>
    </section>
  );
}
