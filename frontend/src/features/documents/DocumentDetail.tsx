import { useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { ArrowLeft, ExternalLink, Search } from "lucide-react";
import { useQuery } from "@tanstack/react-query";
import { request } from "@/lib/api";
import { pdfLinkHandler, pdfObjectUrl } from "@/lib/pdf";
import { notifyError } from "@/lib/notifyError";
import type { components } from "@/types/api.gen";
type Schema = components["schemas"];

export function Highlight({ text, query }: { text: string; query: string }) {
  if (!query) return <>{text}</>;
  const escaped = query.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  return (
    <>
      {text
        .split(new RegExp("(" + escaped + ")", "giu"))
        .map((part, i) => (i % 2 ? <mark key={i}>{part}</mark> : part))}
    </>
  );
}
export function DocumentDetail({ id }: { id: string }) {
  const [params, setParams] = useSearchParams();
  const tab = params.get("tab") ?? "preview";
  const [query, setQuery] = useState("");
  const root = "/documents/" + encodeURIComponent(id);
  const doc = useQuery({
    queryKey: ["document", id],
    queryFn: ({ signal }) => request<Schema["DocumentOut"]>(root, { signal }),
  });
  const pages = useQuery({
    queryKey: ["pages", id],
    enabled: tab === "text",
    queryFn: ({ signal }) =>
      request<Schema["PageOut"][]>(root + "/pages", { signal }),
  });
  // PDF blob: adresinden gösterilir; indirme yöneticisi eklentileri araya giremez (lib/pdf.ts).
  const pdf = useQuery({
    queryKey: ["pdf", id],
    enabled: tab === "preview",
    staleTime: Infinity,
    queryFn: () => pdfObjectUrl(id),
  });
  const chunks = useQuery({
    queryKey: ["chunks", id],
    enabled: tab === "chunks",
    queryFn: ({ signal }) =>
      request<Schema["ChunkOut"][]>(root + "/chunks", { signal }),
  });
  const page = Math.min(
    doc.data?.page_count ?? 1,
    Math.max(1, Number(params.get("page")) || 1),
  );
  const error = doc.error ?? pages.error ?? chunks.error;
  const rows =
    tab === "text"
      ? pages.data?.map((p) => ({
          key: p.number,
          page: p.number,
          text: p.text,
          count: p.text.length,
        }))
      : chunks.data?.map((c) => ({
          key: c.chunk_id,
          page: c.page,
          text: c.text,
          count: c.char_count,
        }));
  return (
    <section className="document-page">
      <header className="page-head">
        <Link
          to="/documents"
          className="glass-btn glass-btn--sm glass-btn--ghost"
        >
          <ArrowLeft size={15} aria-hidden /> Dokümanlar
        </Link>
        {doc.data && (
          <p>
            {doc.data.page_count} sayfa · {doc.data.chunk_count} parça
          </p>
        )}
      </header>
      <h1>{doc.data?.filename ?? "Dokümanlar"}</h1>
      {error && <p role="alert">{error.message}</p>}
      {doc.isPending && <p role="status">Belge yükleniyor…</p>}
      <div className="detail-toolbar">
        <div
          className="detail-tabs glass"
          role="group"
          aria-label="Belge görünümü"
        >
          {[
            ["preview", "Önizleme"],
            ["text", "Metin"],
            ["chunks", "Parçalar"],
          ].map(([value, label]) => (
            <button
              key={value}
              aria-pressed={tab === value}
              onClick={() => setParams({ tab: value, page: String(page) })}
            >
              {label}
            </button>
          ))}
        </div>
        <label className="inline-field">
          <span className="glass-pill">Sayfa</span>
          <input
            className="glass-field"
            type="number"
            min={1}
            max={doc.data?.page_count ?? 1}
            value={page}
            onChange={(e) => setParams({ tab, page: e.target.value })}
          />
        </label>
        {tab === "preview" && doc.data && (
          <a
            className="glass-btn glass-btn--sm"
            href={"/api" + root + "/file#page=" + page}
            target="_blank"
            rel="noreferrer"
            onClick={pdfLinkHandler(id, page, notifyError)}
          >
            <ExternalLink size={15} aria-hidden /> PDF’i ayrı sekmede aç
          </a>
        )}
      </div>
      {tab === "preview" && doc.data && (
        <>
          {pdf.isPending && <p role="status">PDF yükleniyor…</p>}
          {pdf.isError && (
            <p role="alert">PDF açılamadı: {pdf.error.message}</p>
          )}
          {pdf.data && (
            <div className="pdf-frame glass-panel">
              <iframe
                key={page}
                title={doc.data.filename}
                src={pdf.data + "#page=" + page}
              />
            </div>
          )}
        </>
      )}
      {tab !== "preview" && (
        <>
          <label className="inline-field search-field">
            <Search size={16} aria-hidden />
            <input
              className="glass-field"
              type="search"
              aria-label="Metinde ara"
              placeholder="Metinde ara"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
            />
          </label>
          {(pages.isFetching || chunks.isFetching) && (
            <p role="status">Metin yükleniyor…</p>
          )}
          {rows
            ?.filter((row) =>
              row.text
                .toLocaleLowerCase("tr")
                .includes(query.toLocaleLowerCase("tr")),
            )
            .map((row) => (
              <article className="text-page glass-panel" key={row.key}>
                <header>
                  <h2>
                    Sayfa {row.page} · {row.count} karakter
                  </h2>
                  <button
                    className="glass-btn glass-btn--sm"
                    onClick={() =>
                      setParams({ tab: "preview", page: String(row.page) })
                    }
                  >
                    Sayfayı aç
                  </button>
                </header>
                <pre>
                  <Highlight text={row.text} query={query} />
                </pre>
              </article>
            ))}
        </>
      )}
    </section>
  );
}
