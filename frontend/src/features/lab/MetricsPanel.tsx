import { useState } from "react";
import { CheckCircle2, CircleDot, Info } from "lucide-react";
import { QUALITY_GATES, SPEED_GATES, type Gate } from "./gates";

/** Grafik renkleri (dataviz doğrulayıcısı, koyu yüzey #1d130e: bütün denetimler geçti). */
const SERIES = [
  { key: "r1", label: "Recall@1", color: "#8b83e6" },
  { key: "r4", label: "Recall@4", color: "#d9701f" },
] as const;

export interface ExperimentPoint {
  label: string;
  date: string;
  r1: number;
  r4: number;
}

/** experiments.csv satırlarından grafiğe girecek deneyler: aynı etiketin son ölçümü,
 * tarih sırasıyla en son `limit` deney. Virgüllü ondalık ("0,95") okunur. */
export function experimentPoints(
  columns: string[],
  rows: string[][],
  limit = 12,
): ExperimentPoint[] {
  const at = (name: string) => columns.indexOf(name);
  const [iLabel, iDate, i1, i4] = [
    at("etiket"),
    at("tarih"),
    at("recall@1"),
    at("recall@4"),
  ];
  if ([iLabel, i1, i4].includes(-1)) return [];
  const number = (v: string | undefined) =>
    v ? Number(v.replace(",", ".")) : NaN;
  const latest = new Map<string, ExperimentPoint>();
  for (const row of rows) {
    const point = {
      label: row[iLabel],
      date: row[iDate] ?? "",
      r1: number(row[i1]),
      r4: number(row[i4]),
    };
    if (point.label && Number.isFinite(point.r1) && Number.isFinite(point.r4))
      latest.set(point.label, point);
  }
  return [...latest.values()].slice(-limit);
}

function GateCard({ gate }: { gate: Gate }) {
  const Icon =
    gate.state === "pass"
      ? CheckCircle2
      : gate.state === "near"
        ? CircleDot
        : Info;
  const status =
    gate.state === "pass"
      ? "Geçti"
      : gate.state === "near"
        ? "Sınırda"
        : "Bilgi";
  return (
    <li className="gate-card" data-state={gate.state}>
      <span className="gate-card__id">{gate.id}</span>
      <span className="gate-card__title">{gate.title}</span>
      <strong className="gate-card__value">{gate.value}</strong>
      <span className="gate-card__target">
        <Icon size={13} aria-hidden /> {status} · {gate.target}
      </span>
      <span className="gate-card__source">{gate.source}</span>
    </li>
  );
}

/**
 * Deneylerin Recall@1 ve Recall@4'ü: yatay gruplu çubuklar (tek eksen, 0–1). Her deney bir
 * satır; çubuğun üstüne gelince değerler görünür. Tablo görünümü aşağıdaki "Deney
 * sonuçları"dır.
 */
function RecallChart({ points }: { points: ExperimentPoint[] }) {
  const [hover, setHover] = useState<number | null>(null);
  const labelWidth = 190,
    plot = 420,
    row = 30,
    bar = 9;
  const height = points.length * row + 28;
  const x = (v: number) => labelWidth + v * plot;
  return (
    <figure className="recall-chart">
      <figcaption>
        <strong>Arama deneyleri: Recall@1 ve Recall@4</strong>
        <span className="recall-legend">
          {SERIES.map((s) => (
            <span key={s.key}>
              <i style={{ background: s.color }} aria-hidden /> {s.label}
            </span>
          ))}
        </span>
      </figcaption>
      <svg
        viewBox={`0 0 ${labelWidth + plot + 40} ${height}`}
        role="img"
        aria-label="Deneylere göre Recall@1 ve Recall@4 çubuk grafiği"
      >
        {[0, 0.25, 0.5, 0.75, 1].map((t) => (
          <g key={t}>
            <line
              x1={x(t)}
              x2={x(t)}
              y1={0}
              y2={height - 20}
              className="recall-grid"
            />
            <text x={x(t)} y={height - 6} className="recall-tick">
              {t.toLocaleString("tr-TR")}
            </text>
          </g>
        ))}
        {points.map((p, i) => {
          const y = i * row + 6;
          return (
            <g
              key={p.label}
              onMouseEnter={() => setHover(i)}
              onMouseLeave={() => setHover(null)}
              className="recall-row"
              data-hover={hover === i || undefined}
            >
              <rect
                x={0}
                y={y - 3}
                width={labelWidth + plot + 40}
                height={row}
                className="recall-hit"
              />
              <text x={labelWidth - 8} y={y + bar + 3} className="recall-label">
                {p.label.length > 26 ? p.label.slice(0, 25) + "…" : p.label}
              </text>
              {SERIES.map((s, j) => (
                <rect
                  key={s.key}
                  x={labelWidth}
                  y={y + j * (bar + 2)}
                  width={Math.max(1, p[s.key] * plot)}
                  height={bar}
                  rx={2}
                  fill={s.color}
                />
              ))}
              {hover === i && (
                <text
                  x={x(Math.max(p.r1, p.r4)) + 6}
                  y={y + bar + 3}
                  className="recall-value"
                >
                  {p.r1.toLocaleString("tr-TR")} /{" "}
                  {p.r4.toLocaleString("tr-TR")}
                </text>
              )}
            </g>
          );
        })}
      </svg>
    </figure>
  );
}

/** Ölçümler alt sekmesi (F12.6): kalite kapıları, hız hedefleri ve arama deneyleri. */
export function MetricsPanel({ points }: { points: ExperimentPoint[] }) {
  return (
    <div className="metrics-panel">
      <section className="glass-panel">
        <h2>Kalite kapıları</h2>
        <p className="muted">
          Arama, istem ya da model ayarı değişince bu ölçütler yeniden ölçülür.
          Kaynak her kartın altında yazar.
        </p>
        <ul className="gate-grid">
          {QUALITY_GATES.map((g) => (
            <GateCard key={g.id} gate={g} />
          ))}
        </ul>
      </section>
      <section className="glass-panel">
        <h2>Hız hedefleri</h2>
        <p className="muted">Kaynak her kartın altında yazar.</p>
        <ul className="gate-grid">
          {SPEED_GATES.map((g) => (
            <GateCard key={g.id} gate={g} />
          ))}
        </ul>
      </section>
      {points.length > 0 && (
        <section className="glass-panel">
          <RecallChart points={points} />
        </section>
      )}
    </div>
  );
}
