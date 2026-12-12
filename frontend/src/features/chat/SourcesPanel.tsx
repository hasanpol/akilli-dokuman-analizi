import type { ChatMessage } from "./types";
import { pdfLinkHandler } from "@/lib/pdf";
import { notifyError } from "@/lib/notifyError";
export function SourcesPanel({ message }: { message: ChatMessage }) {
  if (!message.sources.length) return null;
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
