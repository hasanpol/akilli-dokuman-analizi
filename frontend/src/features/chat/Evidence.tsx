import { useId, useState, type ReactNode } from "react";
import { Link } from "react-router-dom";
import { ChevronDown, Library, Scale } from "lucide-react";
import type { ChatMessage, Source } from "./types";
import { Disclosure } from "@/components/ui/Disclosure";
import { viewerLinkHandler } from "@/features/sources/viewerStore";
import { kindInfo } from "@/lib/formats";

type SetActive = (n: number | null) => void;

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

/** Atıfsız cevapta (ya da cevap henüz yazılmadan) önde gösterilen kaynak sayısı. */
const UNCITED_VISIBLE = 4;

/**
 * Kaynakları ikiye ayırır (F14.6): cevapta numarası geçenler önde durur, gerisi ayrıca katlanır.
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

function seconds(ms: unknown): string | null {
  return typeof ms === "number" && ms > 0
    ? (ms / 1000).toLocaleString("tr-TR", { maximumFractionDigits: 1 }) + " sn"
    : null;
}

/** Kaynak bağlantısı: tıklayınca kaynak paneli açılır, üstüne gelince metindeki [n] parlar.
 * Kompakt çip ve ayrıntılı kart aynı bağlantıyı kullanır. */
function sourceLink(source: Source, message: ChatMessage, onActive: SetActive) {
  return {
    href:
      "/api/documents/" +
      encodeURIComponent(source.document_id) +
      "/file#page=" +
      source.page,
    target: "_blank",
    rel: "noreferrer",
    onClick: viewerLinkHandler(
      message.sources,
      message.sources.indexOf(source),
    ),
    onMouseEnter: () => onActive(source.n),
    onMouseLeave: () => onActive(null),
    onFocus: () => onActive(source.n),
    onBlur: () => onActive(null),
    "aria-label": `Kaynak ${source.n}: ${source.filename}, sayfa ${source.page}`,
  };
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
  active: number | null;
  onActive: SetActive;
}) {
  const { icon: Icon, label } = kindInfo(kindOf(source.filename));
  const ratio = top > 0 && source.score ? source.score / top : null;
  return (
    <li>
      <a
        className="source-card"
        data-active={active === source.n || undefined}
        {...sourceLink(source, message, onActive)}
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

/** Bir ayrıntıyı açan cam kapsül. */
function Tab({
  kind,
  open,
  controls,
  onToggle,
  title,
  children,
}: {
  kind: "basis" | "sources";
  open: boolean;
  controls: string;
  onToggle: () => void;
  title?: string;
  children: ReactNode;
}) {
  return (
    <button
      type="button"
      className="evidence-tab"
      data-kind={kind}
      aria-expanded={open}
      aria-controls={controls}
      title={title}
      onClick={onToggle}
    >
      {children}
      <ChevronDown className="chevron" size={13} aria-hidden />
    </button>
  );
}

/** Kapalı görünümde adı yazılan kaynak sayısı; gerisi "+N". */
const CHIPS = 2;

/**
 * Cevabın kanıtı (F12.2, F14.3, F15.4). Varsayılan kapalıdır ve iki ince satırdır:
 *
 *   [Değerlendirme ▾] │ [2 kaynak ▾] [6] dosya s. 8  [7] dosya s. 9
 *   Ministral 8B · 22,3 sn ▾                         Kopyala  Yeniden üret
 *
 * Değerlendirme (modelin dayandığı hüküm ve akıl yürütmesi) soğuk beyaz, kaynaklar bakır karttır;
 * ayrı ayrı açılır. Alt satırdaki model adı teknik ayrıntıyı (süreler, parça sayısı, arama
 * metni) açar. Metindeki `[n]` ile n. kaynak karşılıklı parlar (`active`).
 */
export function Evidence({
  message,
  basis,
  modelName,
  streaming,
  active,
  onActive,
  actions,
}: {
  message: ChatMessage;
  /** Hüküm ve değerlendirme metni (çizilmiş); yoksa kapsülü de yoktur. */
  basis?: ReactNode;
  modelName?: string;
  streaming: boolean;
  active: number | null;
  onActive: SetActive;
  /** Kopyala, Yeniden üret. */
  actions?: ReactNode;
}) {
  const id = useId();
  const [open, setOpen] = useState({
    basis: false,
    sources: false,
    rest: false,
    tech: false,
  });
  const toggle = (key: keyof typeof open) =>
    setOpen((o) => ({ ...o, [key]: !o[key] }));
  const { sources } = message;
  const report = !!message.prompt_version?.startsWith("doc_report");
  const { shown, rest } = splitSources(message);
  const cited = rest.length > 0 && /\[\d+\]/.test(message.content);
  const count = cited ? shown.length : sources.length;
  const top = Math.max(...sources.map((s) => s.score ?? 0), 0);

  const metrics = message.metrics as Record<string, unknown>;
  const total = seconds(metrics.total_ms);
  const name = modelName ?? message.model_id;
  const facts = [
    ["Model", name],
    [
      "Kaynak",
      cited
        ? `${sources.length} parçadan ${shown.length} kaynak`
        : sources.length
          ? `${sources.length} kaynak`
          : null,
    ],
    ["İlk token", seconds(metrics.ttft_ms)],
    ["Toplam süre", total],
    ["Arama metni", message.search_query || null],
  ].filter((fact): fact is [string, string] => !!fact[1]);
  const tech = !streaming && facts.length > 1;

  const cards = (list: Source[]) => (
    <ul className="source-list">
      {list.map((source) => (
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

  if (!basis && !sources.length && !tech && !actions) return null;
  return (
    <section className="evidence" aria-label="Cevabın kanıtı">
      {(basis || sources.length > 0) && (
        <div className="evidence-bar">
          {basis && (
            <Tab
              kind="basis"
              open={open.basis}
              controls={id + "basis"}
              onToggle={() => toggle("basis")}
              title="Modelin dayandığı hüküm ve değerlendirmesi"
            >
              <Scale size={14} aria-hidden /> Değerlendirme
            </Tab>
          )}
          {basis && sources.length > 0 && (
            <span className="evidence-divider" aria-hidden />
          )}
          {sources.length > 0 && (
            <div className="evidence-sources">
              <Tab
                kind="sources"
                open={open.sources}
                controls={id + "sources"}
                onToggle={() => toggle("sources")}
                title={
                  report ? "Analiz edilen dokümanlar" : "Kaynak alıntıları"
                }
              >
                <Library size={14} aria-hidden />
                {report ? `${count} doküman` : `${count} kaynak`}
              </Tab>
              {/* Açılınca aynı kaynaklar kart olarak altta durur; çipler yinelenmez. */}
              {!open.sources &&
                !streaming &&
                shown.slice(0, CHIPS).map((source) => {
                  const { icon: Icon } = kindInfo(kindOf(source.filename));
                  return report ? (
                    <Link
                      key={source.n}
                      className="source-chip"
                      to={"/documents/" + source.document_id + "?tab=analysis"}
                      title={source.filename}
                    >
                      <Icon size={12} aria-hidden />
                      <span className="source-chip__file">
                        {source.filename}
                      </span>
                    </Link>
                  ) : (
                    <a
                      key={source.n}
                      className="source-chip"
                      data-active={active === source.n || undefined}
                      title={source.filename + " · s. " + source.page}
                      {...sourceLink(source, message, onActive)}
                    >
                      <b>[{source.n}]</b>
                      <Icon size={12} aria-hidden />
                      <span className="source-chip__file">
                        {source.filename}
                      </span>
                      <span className="source-chip__page">
                        s. {source.page}
                      </span>
                    </a>
                  );
                })}
              {!open.sources && !streaming && count > CHIPS && (
                <button
                  type="button"
                  className="source-chip source-chip--more"
                  aria-label={`${count - CHIPS} kaynak daha göster`}
                  onClick={() => toggle("sources")}
                >
                  +{count - CHIPS}
                </button>
              )}
            </div>
          )}
        </div>
      )}
      {basis && (
        <Disclosure id={id + "basis"} open={open.basis}>
          <div className="evidence-card markdown" data-kind="basis">
            <h3>
              <Scale size={14} aria-hidden /> Dayanak: hüküm ve değerlendirme
            </h3>
            {basis}
          </div>
        </Disclosure>
      )}
      {sources.length > 0 && (
        <Disclosure id={id + "sources"} open={open.sources}>
          <div className="evidence-card" data-kind="sources">
            <h3>
              <Library size={14} aria-hidden />{" "}
              {report ? "Analiz edilen dokümanlar" : "Kaynaklar"}
            </h3>
            {report ? (
              <>
                <p>
                  Bu cevap birkaç parçadan değil, dokümanın tamamından
                  çıkarıldı. Sayfa atıfları (s. N) biçimindedir.
                </p>
                {sources.map((source) => (
                  <p key={source.n}>
                    {source.filename} ·{" "}
                    <Link
                      to={"/documents/" + source.document_id + "?tab=analysis"}
                    >
                      Analizi doküman sayfasında aç
                    </Link>
                  </p>
                ))}
              </>
            ) : (
              <>
                {cards(shown)}
                {rest.length > 0 && (
                  <>
                    <button
                      type="button"
                      className="evidence-more"
                      aria-expanded={open.rest}
                      aria-controls={id + "rest"}
                      onClick={() => toggle("rest")}
                    >
                      <ChevronDown className="chevron" size={13} aria-hidden />
                      Modele verilen diğer parçalar ({rest.length})
                    </button>
                    <Disclosure id={id + "rest"} open={open.rest}>
                      {cards(rest)}
                    </Disclosure>
                  </>
                )}
              </>
            )}
          </div>
        </Disclosure>
      )}
      {(tech || actions) && (
        <div className="evidence-foot">
          {tech && (
            <button
              type="button"
              className="evidence-more"
              aria-expanded={open.tech}
              aria-controls={id + "tech"}
              title="Süreler, parça sayısı ve arama metni"
              onClick={() => toggle("tech")}
            >
              {[name, total].filter(Boolean).join(" · ")}
              <ChevronDown className="chevron" size={13} aria-hidden />
            </button>
          )}
          {actions}
        </div>
      )}
      {tech && (
        <Disclosure id={id + "tech"} open={open.tech}>
          <dl className="evidence-facts">
            {facts.map(([label, value]) => (
              <div key={label}>
                <dt>{label}</dt>
                <dd>{value}</dd>
              </div>
            ))}
          </dl>
        </Disclosure>
      )}
    </section>
  );
}
