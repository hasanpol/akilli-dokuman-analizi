import { Link } from "react-router-dom";
import type { ChatMessage } from "./types";
import { pdfLinkHandler } from "@/lib/pdf";
import { notifyError } from "@/lib/notifyError";
export function SourcesPanel({ message }: { message: ChatMessage }) {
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
  return (
    <details className="sources-panel">
      <summary>Kullanılan parçalar ({message.sources.length})</summary>
      <p>Arama metni · {message.search_query || "Kayıtlı değil"}</p>
      {message.sources.map((source) => (
        <section key={source.n}>
          <h3>
            [{source.n}] {source.filename} · s. {source.page}
          </h3>
          <p>
            Skor ·{" "}
            {source.score === null
              ? "Kayıtlı değil"
              : source.score.toLocaleString("tr-TR", {
                  maximumFractionDigits: 4,
                })}
          </p>
          <blockquote>{source.text}</blockquote>
          <a
            href={
              "/api/documents/" +
              encodeURIComponent(source.document_id) +
              "/file#page=" +
              source.page
            }
            target="_blank"
            rel="noreferrer"
            onClick={pdfLinkHandler(
              source.document_id,
              source.page,
              notifyError,
            )}
          >
            Kaynak sayfayı aç
          </a>
        </section>
      ))}
    </details>
  );
}
