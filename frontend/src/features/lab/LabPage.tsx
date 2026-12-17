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
import { MetricsPanel, experimentPoints } from "./MetricsPanel";
import { Select } from "@/components/ui/Controls";
import { ANSWER_DEFAULTS } from "@/app/preferences";
const [columns, ...rows] = parseCsv(experiments);
const points = experimentPoints(columns, rows);

/** Aynı parça bütün yöntem sütunlarında aynı renkte (F12.6). Birden çok yöntemin bulduğu
 * parçalar sabit sırayla renk alır; yalnız bir yöntemin bulduğu parça renksiz kalır. */
const CHUNK_COLORS = [
  "#338ced",
  "#e76624",
  "#00a888",
  "#d28e05",
  "#e24d8b",
  "#0aac23",
  "#9887ef",
  "#eb6263",
];
export function sharedChunkColors(
  methods: { hits: { chunk_id: string }[] }[],
): Map<string, string> {
  const seen = new Map<string, number>();
  for (const m of methods)
    for (const h of m.hits)
      seen.set(h.chunk_id, (seen.get(h.chunk_id) ?? 0) + 1);
  const colors = new Map<string, string>();
  for (const [id, count] of seen)
    if (count > 1 && colors.size < CHUNK_COLORS.length)
      colors.set(id, CHUNK_COLORS[colors.size]);
  return colors;
}

const TABS = [
  ["search", "Arama denemesi"],
  ["prompt", "İstem"],
  ["metrics", "Ölçümler"],
] as const;
type Tab = (typeof TABS)[number][0];

export function LabPage() {
  const [tab, setTab] = useState<Tab>("search");
  const [query, setQuery] = useState(""),
    [scope, setScope] = useState<string[]>([]);
  const [model, setModel] = useState(ANSWER_DEFAULTS.model),
    [k, setK] = useState(12),
    [depth, setDepth] = useState(20);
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
  const colors = sharedChunkColors(search.data?.results ?? []);
  return (
    <section className="lab-page">
      <header className="page-head">
        <h1>Laboratuvar</h1>
        <p>Arama yöntemlerini aynı soruda yan yana karşılaştır.</p>
      </header>
      <div
        className="detail-tabs glass"
        role="group"
        aria-label="Laboratuvar bölümü"
      >
        {TABS.map(([value, label]) => (
          <button
            key={value}
            type="button"
            aria-pressed={tab === value}
            onClick={() => setTab(value)}
          >
            {label}
          </button>
        ))}
      </div>
      {tab === "search" && (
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
                value={query}
                onChange={(e) => setQuery(e.target.value)}
              />
            </label>
            <div className="lab-field">
              {/* Cam Select (F12.7): kenar çubuğundaki model seçicisiyle aynı bileşen. */}
              <Select
                label="Model"
                value={model}
                options={(models.data ?? []).map((m) => ({
                  value: m.id,
                  label: m.label,
                }))}
                onValueChange={(id) => {
                  if (id) setModel(id);
                }}
              />
            </div>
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
      )}
      {(search.error ?? docs.error ?? models.error) && (
        <p role="alert">
          {(search.error ?? docs.error ?? models.error)?.message}
        </p>
      )}
      {tab === "search" && search.data && (
        <div className="lab-results">
          <p className="muted">Aranan sorgu · {search.data.query}</p>
          <div className="method-results">
            {search.data.results.map((method) => {
              const top = Math.max(...method.hits.map((h) => h.score), 0);
              return (
                <section key={method.method} className="glass-panel">
                  <h2>{method.name}</h2>
                  <p className="muted">
                    {method.elapsed_ms.toFixed(1)} ms
                    {method.active && (
                      <>
                        {" "}
                        ·{" "}
                        <span className="glass-pill">Sohbette kullanılan</span>
                      </>
                    )}
                  </p>
                  {method.hits.map((hit) => (
                    <details
                      key={hit.chunk_id}
                      className="method-hit"
                      style={
                        colors.has(hit.chunk_id)
                          ? { borderLeftColor: colors.get(hit.chunk_id) }
                          : undefined
                      }
                      data-shared={colors.has(hit.chunk_id) || undefined}
                    >
                      <summary>
                        {hit.rank}. {hit.filename} · s. {hit.page} ·{" "}
                        {hit.score.toFixed(4)}
                        <span className="score-bar" aria-hidden>
                          <i
                            style={{
                              width:
                                (top > 0
                                  ? Math.round((hit.score / top) * 100)
                                  : 0) + "%",
                            }}
                          />
                        </span>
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
              );
            })}
          </div>
          <p className="muted">
            Renkli kenar: aynı parça birden çok yöntemde bulundu (aynı parça
            aynı renk).
          </p>
        </div>
      )}
      {tab === "prompt" && !search.data && (
        <p className="glass-panel muted">
          Önce "Arama denemesi" sekmesinde bir arama yap; modele gidecek
          parçalar ve istemin kendisi burada görünür.
        </p>
      )}
      {tab === "prompt" && search.data && (
        <div className="lab-results">
          <details className="lab-details glass-panel" open>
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
          <details className="lab-details glass-panel" open>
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
      {tab === "metrics" && <MetricsPanel points={points} />}
      {tab === "metrics" && (
        <details className="lab-details glass-panel">
          <summary>Deney sonuçları, tablo ({rows.length})</summary>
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
      )}
    </section>
  );
}
