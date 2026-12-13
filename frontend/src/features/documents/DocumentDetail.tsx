import { useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { ArrowLeft, Download, ExternalLink, Info, Search } from "lucide-react";
import { useQuery } from "@tanstack/react-query";
import { request } from "@/lib/api";
import { pdfLinkHandler, pdfObjectUrl } from "@/lib/pdf";
import { notifyError } from "@/lib/notifyError";
import type { components } from "@/types/api.gen";
import { kindInfo, sizeText } from "@/lib/formats";
import { AnalysisPanel } from "./AnalysisPanel";
import { useMediaQuery } from "@/hooks/useMediaQuery";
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
/** Önden analiz sırada ya da sürüyor mu (F11.5)? */
export function prefetching(state: string | undefined): boolean {
  return state === "queued" || state === "running";
}

export function DocumentDetail({ id }: { id: string }) {
  const [params, setParams] = useSearchParams();
  // Geniş ekranda bölünmüş görünüm (F12.5): solda önizleme hep açık, sağda Analiz / Metin /
  // Parçalar. Dar ekranda önizleme de bir sekmedir.
  const wide = useMediaQuery("(min-width: 1100px)");
  const requested = params.get("tab") ?? (wide ? "analysis" : "preview");
  const tab = wide && requested === "preview" ? "analysis" : requested;
  const [query, setQuery] = useState("");
  const root = "/documents/" + encodeURIComponent(id);
  const doc = useQuery({
    queryKey: ["document", id],
    queryFn: ({ signal }) => request<Schema["DocumentOut"]>(root, { signal }),
    // Analiz arka planda hazırlanıyorsa (F11.5) durum birkaç saniyede bir yenilenir.
    refetchInterval: (query) =>
      prefetching(query.state.data?.analysis_state) ? 3000 : false,
  });
  const unit = doc.data?.unit ?? "sayfa";
  const Unit = unit.charAt(0).toLocaleUpperCase("tr") + unit.slice(1);
  const pages = useQuery({
    queryKey: ["pages", id],
    enabled: tab === "text",
    queryFn: ({ signal }) =>
      request<Schema["PageOut"][]>(root + "/pages", { signal }),
  });
  // PDF blob: adresinden gösterilir; indirme yöneticisi eklentileri araya giremez (lib/pdf.ts).
  const pdf = useQuery({
    queryKey: ["pdf", id],
    enabled: wide || tab === "preview",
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
  // Sayfaya git: geniş ekranda soldaki önizleme o sayfaya geçer, sekme yerinde kalır.
  const showPage = (n: number) =>
    setParams({ tab: wide ? tab : "preview", page: String(n) });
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
  const preview = doc.data && (
    <>
      {pdf.isPending && <p role="status">PDF yükleniyor…</p>}
      {pdf.isError && <p role="alert">PDF açılamadı: {pdf.error.message}</p>}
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
  );
  return (
    <section className="document-page" data-split={wide || undefined}>
      <header className="page-head">
        <Link
          to="/documents"
          className="glass-btn glass-btn--sm glass-btn--ghost"
        >
          <ArrowLeft size={15} aria-hidden /> Dokümanlar
        </Link>
        {doc.data && (
          <p>
            {kindInfo(doc.data.kind).label} · {sizeText(doc.data)} ·{" "}
            {doc.data.chunk_count} parça
          </p>
        )}
      </header>
      <h1>{doc.data?.filename ?? "Dokümanlar"}</h1>
      {doc.data && (doc.data.kind !== "pdf" || doc.data.notes.length > 0) && (
        <div className="document-notes glass-panel">
          {doc.data.kind !== "pdf" && (
            <p>
              <Info size={14} aria-hidden /> Önizleme, dosyadan üretilmiş bir
              PDF’tir; atıflardaki {unit} numaraları bu önizlemeye göredir.{" "}
              <a
                href={"/api" + root + "/original"}
                download
                className="glass-btn glass-btn--sm glass-btn--ghost"
              >
                <Download size={14} aria-hidden /> Orijinali indir
              </a>
            </p>
          )}
          {doc.data.notes.length > 0 && (
            <ul>
              {doc.data.notes.map((note) => (
                <li key={note}>{note}</li>
              ))}
            </ul>
          )}
        </div>
      )}
      {error && <p role="alert">{error.message}</p>}
      {doc.isPending && <p role="status">Belge yükleniyor…</p>}
      <div className="detail-toolbar">
        <div
          className="detail-tabs glass"
          role="group"
          aria-label="Belge görünümü"
        >
          {[
            ...(wide ? [] : [["preview", "Önizleme"]]),
            ["analysis", "Analiz"],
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
          <span className="glass-pill">{Unit}</span>
          <input
            className="glass-field"
            type="number"
            min={1}
            max={doc.data?.page_count ?? 1}
            value={page}
            onChange={(e) => setParams({ tab, page: e.target.value })}
          />
        </label>
        {(wide || tab === "preview") && doc.data && (
          <a
            className="glass-btn glass-btn--sm"
            href={"/api" + root + "/file#page=" + page}
            target="_blank"
            rel="noreferrer"
            onClick={pdfLinkHandler(id, page, notifyError)}
          >
            <ExternalLink size={15} aria-hidden /> Ayrı sekmede aç
          </a>
        )}
      </div>
      <div className="detail-split">
        {(wide || tab === "preview") && (
          <div className="detail-preview">{preview}</div>
        )}
        <div className="detail-content">
          {tab === "analysis" && (
            <AnalysisPanel
              documentId={id}
              prefetching={prefetching(doc.data?.analysis_state)}
              filename={doc.data?.filename}
              onPage={showPage}
            />
          )}
          {(tab === "text" || tab === "chunks") && (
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
                        {Unit} {row.page} · {row.count} karakter
                      </h2>
                      <button
                        className="glass-btn glass-btn--sm"
                        onClick={() => showPage(row.page)}
                      >
                        {unit === "slayt" ? "Slaytı aç" : "Sayfayı aç"}
                      </button>
                    </header>
                    <pre>
                      <Highlight text={row.text} query={query} />
                    </pre>
                  </article>
                ))}
            </>
          )}
        </div>
      </div>
    </section>
  );
}
