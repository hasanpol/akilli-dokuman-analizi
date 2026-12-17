import { Link } from "react-router-dom";
import type { ChatMessage, Source } from "./types";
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

function sourceCount(message: ChatMessage): string {
  const total = message.sources.length;
  const { shown, rest } = splitSources(message);
  return rest.length && /\[\d+\]/.test(message.content)
    ? `${total} parçadan ${shown.length} kaynak`
    : `${total} kaynak`;
}

function seconds(ms: unknown): string | null {
  return typeof ms === "number" && ms > 0
    ? (ms / 1000).toLocaleString("tr-TR", { maximumFractionDigits: 1 }) + " sn"
    : null;
}

/** Atıfsız cevapta (ya da cevap henüz yazılmadan) açıkta duran kart sayısı. */
const UNCITED_VISIBLE = 4;

/**
 * Kaynakları ikiye ayırır (F14.6): cevapta numarası geçenler açıkta durur, gerisi katlanır.
 * Modele 10–15 parça gider; hepsini göstermek hangisinin kullanıldığını gizliyordu.
 */
export function splitSources(message: ChatMessage): {
  shown: Source[];
  rest: Source[];
} {
  const cited = new Set(
    [...message.content.matchAll(/\[(\d+)\]/g)].map((m) => Number(m[1])),
  );
  const shown = message.sources.filter((s) => cited.has(s.n));
  if (shown.length)
    return { shown, rest: message.sources.filter((s) => !cited.has(s.n)) };
  return {
    shown: message.sources.slice(0, UNCITED_VISIBLE),
    rest: message.sources.slice(UNCITED_VISIBLE),
  };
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
    message.sources.length ? sourceCount(message) : null,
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

/** Bir kaynak kartı: biçim simgesi, dosya, sayfa, iki satır alıntı ve skor çubuğu. */
function SourceCard({
  source,
  message,
  top,
  active,
  onActive,
}: {
  source: Source;
  message: ChatMessage;
  top: number;
  active?: number | null;
  onActive?: (n: number | null) => void;
}) {
  const { icon: Icon, label } = kindInfo(kindOf(source.filename));
  const ratio = top > 0 && source.score ? source.score / top : null;
  return (
    <li>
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
        onClick={viewerLinkHandler(
          message.sources,
          message.sources.indexOf(source),
        )}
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
}

/**
 * Kaynak kartları (F12.2, F14.6): cevapta atıf yapılanlar görünür, modele verilen öbür
 * parçalar katlanır. Skor çubuğu bu cevabın en yüksek skoruna göredir. Karta tıklamak kaynak
 * panelini açar. Metindeki `[n]` ile n. kart karşılıklı parlar (`active`).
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
  const { shown, rest } = splitSources(message);
  const cards = (sources: Source[]) => (
    <ul>
      {sources.map((source) => (
        <SourceCard
          key={source.n}
          source={source}
          message={message}
          top={top}
          active={active}
          onActive={onActive}
        />
      ))}
    </ul>
  );
  return (
    <section className="source-cards" aria-label="Kaynaklar">
      {cards(shown)}
      {rest.length > 0 && (
        <details className="sources-panel">
          <summary>Modele verilen diğer parçalar ({rest.length})</summary>
          {cards(rest)}
        </details>
      )}
      <details className="sources-panel">
        <summary>Arama ayrıntısı</summary>
        <p>Arama metni · {message.search_query || "Kayıtlı değil"}</p>
      </details>
    </section>
  );
}
