import { useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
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
      <Link to="/documents">← Dokümanlar</Link>
      <h1>{doc.data?.filename ?? "Dokümanlar"}</h1>
      {error && <p role="alert">{error.message}</p>}
      {doc.isPending && <p role="status">Belge yükleniyor…</p>}
      <div className="detail-tabs" role="group" aria-label="Belge görünümü">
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
      <label>
        Sayfa{" "}
        <input
          type="number"
          min={1}
          max={doc.data?.page_count ?? 1}
          value={page}
          onChange={(e) => setParams({ tab, page: e.target.value })}
        />
      </label>
      {tab === "preview" && doc.data && (
        <>
          <a
            href={"/api" + root + "/file#page=" + page}
            target="_blank"
            rel="noreferrer"
            onClick={pdfLinkHandler(id, page, notifyError)}
          >
            PDF’i ayrı sekmede aç
          </a>
          {pdf.isPending && <p role="status">PDF yükleniyor…</p>}
          {pdf.isError && (
            <p role="alert">PDF açılamadı: {pdf.error.message}</p>
          )}
          {pdf.data && (
            <iframe
              key={page}
              title={doc.data.filename}
              src={pdf.data + "#page=" + page}
            />
          )}
        </>
      )}
      {tab !== "preview" && (
        <>
          <input
            aria-label="Metinde ara"
            placeholder="Metinde ara"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
          />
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
              <article className="text-page" key={row.key}>
                <h2>
                  Sayfa {row.page} · {row.count} karakter
                </h2>
                <button
                  onClick={() =>
                    setParams({ tab: "preview", page: String(row.page) })
                  }
                >
                  Sayfayı aç
                </button>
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
