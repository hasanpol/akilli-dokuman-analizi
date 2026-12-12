import { useState } from "react";
import { Link } from "react-router-dom";
import { useMutation } from "@tanstack/react-query";
import { Search } from "lucide-react";
import {
  useList,
  useModels,
  type DocumentInfo,
} from "@/components/layout/sidebarData";
import { request, json } from "@/lib/api";
import type { components } from "@/types/api.gen";
import experiments from "../../../../eval/results/experiments.csv?raw";
import { parseCsv } from "./csv";
const [columns, ...rows] = parseCsv(experiments);

export function LabPage() {
  const [query, setQuery] = useState(""),
    [scope, setScope] = useState<string[]>([]);
  const [model, setModel] = useState("ministral-3b"),
    [k, setK] = useState(4),
    [depth, setDepth] = useState(10);
  const docs = useList<DocumentInfo>("documents"),
    models = useModels();
  const search = useMutation({
    mutationFn: () =>
      request<components["schemas"]["SearchOut"]>(
        "/search",
        json("POST", {
          query,
          scope: scope.length ? scope : null,
          k,
          depth,
          model_id: model,
        }),
      ),
  });
  return (
    <section className="lab-page">
      <header className="page-head">
        <h1>Laboratuvar</h1>
        <p>Arama yöntemlerini aynı soruda yan yana karşılaştır.</p>
      </header>
      <form
        className="lab-form glass-panel"
        onSubmit={(e) => {
          e.preventDefault();
          search.mutate();
        }}
      >
        {/* Üst satır: sorgu, model, modele gidecek parça sayısı. */}
        <div className="lab-row">
          <label className="lab-field">
            <span className="glass-pill">Arama sorgusu</span>
            <input
              className="glass-field"
              required
              maxLength={2000}
              placeholder="Ör. İşverenin yükümlülükleri neler?"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
            />
          </label>
          <label className="lab-field">
            <span className="glass-pill">Model</span>
            <select
              className="glass-field"
              value={model}
              onChange={(e) => setModel(e.target.value)}
            >
              {models.data?.map((m) => (
                <option key={m.id} value={m.id}>
                  {m.label}
                </option>
              ))}
            </select>
          </label>
          <label className="lab-field">
            <span className="glass-pill">Modele gönderilecek parça</span>
            <input
              className="glass-field"
              type="number"
              min={1}
              max={20}
              value={k}
              onChange={(e) => setK(e.target.valueAsNumber)}
            />
          </label>
        </div>
        {/* Alt blok: aday sayısı ve kapsam alt alta, biraz aralıklı. */}
        <div className="lab-stack">
          <label className="lab-field lab-field--narrow">
            <span className="glass-pill">Aday sayısı</span>
            <input
              className="glass-field"
              type="number"
              min={1}
              max={30}
              value={depth}
              onChange={(e) => setDepth(e.target.valueAsNumber)}
            />
          </label>
          <fieldset className="lab-scope">
            <legend className="glass-pill">Kapsam</legend>
            <span className="muted">Seçim boşsa tüm kütüphanede aranır.</span>
            <div className="chips">
              {docs.data?.map((d) => (
                <label key={d.id} className="glass-chip">
                  <input
                    type="checkbox"
                    checked={scope.includes(d.id)}
                    onChange={(e) =>
                      setScope(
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
          </fieldset>
        </div>
        <div className="lab-actions">
          <button
            className="glass-btn glass-btn--primary"
            disabled={search.isPending || !query.trim()}
          >
            <Search size={16} aria-hidden />
            {search.isPending ? "Aranıyor…" : "Ara"}
          </button>
        </div>
      </form>
      {(search.error ?? docs.error ?? models.error) && (
        <p role="alert">
          {(search.error ?? docs.error ?? models.error)?.message}
        </p>
      )}
      {search.data && (
        <div className="lab-results">
          <p className="muted">Aranan sorgu · {search.data.query}</p>
          <div className="method-results">
            {search.data.results.map((method) => (
              <section key={method.method} className="glass-panel">
                <h2>{method.name}</h2>
                <p className="muted">
                  {method.elapsed_ms.toFixed(1)} ms
                  {method.active && (
                    <>
                      {" "}
                      · <span className="glass-pill">Sohbette kullanılan</span>
                    </>
                  )}
                </p>
                {method.hits.map((hit) => (
                  <details key={hit.chunk_id}>
                    <summary>
                      {hit.rank}. {hit.filename} · s. {hit.page} ·{" "}
                      {hit.score.toFixed(4)}
                    </summary>
                    <p>{hit.text}</p>
                    <Link
                      className="glass-btn glass-btn--sm"
                      to={
                        "/documents/" +
                        hit.document_id +
                        "?tab=preview&page=" +
                        hit.page
                      }
                    >
                      Sayfayı aç
                    </Link>
                  </details>
                ))}
              </section>
            ))}
          </div>
          <details className="lab-details glass-panel">
            <summary>
              Modele gidecek parçalar ({search.data.sources.length})
            </summary>
            {search.data.sources.map((s) => (
              <article key={s.n}>
                <h3>
                  [{s.n}] {s.filename} · s. {s.page}
                </h3>
                <pre>{s.text}</pre>
              </article>
            ))}
          </details>
          <details className="lab-details glass-panel">
            <summary>
              İstem önizlemesi · {search.data.prompt_version} · yaklaşık{" "}
              {search.data.prompt_tokens_estimate} token
            </summary>
            <pre>
              {search.data.prompt_text ||
                search.data.prompt_messages
                  .map((m) => m.role + "\n" + m.content)
                  .join("\n\n")}
            </pre>
          </details>
        </div>
      )}
      <details className="lab-details glass-panel">
        <summary>Deney sonuçları ({rows.length})</summary>
        <p className="muted">
          Derleme sırasında eval/results/experiments.csv dosyasından alınır.
        </p>
        <div className="table-scroll">
          <table>
            <caption className="sr-only">Kaydedilmiş arama deneyleri</caption>
            <thead>
              <tr>
                {columns.map((c) => (
                  <th scope="col" key={c}>
                    {c}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {rows.map((row, i) => (
                <tr key={i}>
                  {row.map((cell, j) => (
                    <td key={j}>{cell}</td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </details>
    </section>
  );
}
