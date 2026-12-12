import { useState } from "react";
import { useMutation } from "@tanstack/react-query";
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
      <h1>Laboratuvar</h1>
      <form
        onSubmit={(e) => {
          e.preventDefault();
          search.mutate();
        }}
      >
        <label>
          Arama sorgusu
          <input
            required
            maxLength={2000}
            value={query}
            onChange={(e) => setQuery(e.target.value)}
          />
        </label>
        <label>
          Model
          <select value={model} onChange={(e) => setModel(e.target.value)}>
            {models.data?.map((m) => (
              <option key={m.id} value={m.id}>
                {m.label}
              </option>
            ))}
          </select>
        </label>
        <label>
          Modele gönderilecek parça
          <input
            type="number"
            min={1}
            max={20}
            value={k}
            onChange={(e) => setK(e.target.valueAsNumber)}
          />
        </label>
        <label>
          Aday sayısı
          <input
            type="number"
            min={1}
            max={30}
            value={depth}
            onChange={(e) => setDepth(e.target.valueAsNumber)}
          />
        </label>
        <fieldset>
          <legend>Kapsam · seçim boşsa tüm kütüphane</legend>
          {docs.data?.map((d) => (
            <label key={d.id}>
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
        </fieldset>
        <button disabled={search.isPending || !query.trim()}>
          {search.isPending ? "Aranıyor…" : "Ara"}
        </button>
      </form>
      {(search.error ?? docs.error ?? models.error) && (
        <p role="alert">
          {(search.error ?? docs.error ?? models.error)?.message}
        </p>
      )}
      {search.data && (
        <div>
          <p>Aranan sorgu · {search.data.query}</p>
          <div className="method-results">
            {search.data.results.map((method) => (
              <section key={method.method}>
                <h2>
                  {method.name}
                  {method.active ? " · Sohbette kullanılan" : ""}
                </h2>
                <p>{method.elapsed_ms.toFixed(1)} ms</p>
                {method.hits.map((hit) => (
                  <details key={hit.chunk_id}>
                    <summary>
                      {hit.rank}. {hit.filename} · s. {hit.page} ·{" "}
                      {hit.score.toFixed(4)}
                    </summary>
                    <p>{hit.text}</p>
                    <a
                      href={
                        "/documents/" + hit.document_id + "?page=" + hit.page
                      }
                    >
                      Sayfayı aç
                    </a>
                  </details>
                ))}
              </section>
            ))}
          </div>
          <details>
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
          <details>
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
      <details>
        <summary>Deney sonuçları ({rows.length})</summary>
        <p>
          Derleme sırasında eval/results/experiments.csv dosyasından alınır.
        </p>
        <div className="table-scroll">
          <table>
            <caption>Kaydedilmiş arama deneyleri</caption>
            <thead>
              <tr>
                {columns.map((c) => (
                  <th scope="col" key={c}>{c}</th>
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
