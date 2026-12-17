import { FileUp, ListChecks, Scale, ScrollText, Sigma } from "lucide-react";
import { AnalysisMark } from "@/components/ui/AnalysisMark";
import type { DocumentInfo } from "@/components/layout/sidebarData";
import { FORMAT_HINT, kindInfo } from "@/lib/formats";
import type { Stage } from "./useChatStream";

/**
 * Öneri kartları (F12.4). Yalnız kullanıcının yazabileceği bir soruyu gönderir; istem ya da
 * arama değişmez (değerlendirme kapısı gerekmez).
 */
export const SUGGESTIONS = [
  { icon: ScrollText, text: "Bu dokümanı kısaca özetle." },
  {
    icon: ListChecks,
    text: "Önemli tarihler, süreler ve yükümlülükler nelerdir?",
  },
  { icon: Sigma, text: "Dokümandaki önemli sayıları ve tutarları listele." },
  { icon: Scale, text: "Kimin hangi sorumluluğu var?" },
];

/**
 * Boş sohbet ekranı (F12.4):
 *  - kütüphane boşsa büyük bir bırakma alanı (dosya pencerenin her yerine bırakılabilir);
 *  - kapsam boşsa ya da birden çok dokümansa, tek dokümana inmek için hızlı seçim;
 *  - tek doküman seçiliyse şablon öneri kartları.
 */
export function EmptyChat({
  documents,
  scope,
  onScope,
  onPick,
  onAsk,
}: {
  documents: DocumentInfo[] | undefined;
  scope: string[];
  onScope: (ids: string[]) => void;
  onPick: () => void;
  onAsk: (text: string) => void;
}) {
  const ready = (documents ?? []).filter((d) => d.status === "ready");
  return (
    <div className="chat-empty">
      {/* Cam küre içinde analiz işareti: yavaşça süzülür, çevresinde yeşil bir hale
          nefes alır (hareket azaltmada durağan). Yalnız CSS; WebGL cam kullanılmaz. */}
      <div className="hero-orb" aria-hidden>
        <span className="hero-orb__halo" />
        <span className="hero-orb__glass">
          <AnalysisMark size={46} />
        </span>
      </div>
      <h2 className="hero-title">
        Dokümanların hakkında{" "}
        <span className="hero-title__accent">ne öğrenmek istersin?</span>
      </h2>
      {documents && !documents.length ? (
        <button type="button" className="drop-zone" onClick={onPick}>
          <FileUp size={30} aria-hidden />
          <strong>Dosyanı buraya bırak ya da seç</strong>
          <small>{FORMAT_HINT}</small>
        </button>
      ) : scope.length !== 1 && ready.length > (scope.length ? 1 : 0) ? (
        <section className="quick-pick" aria-label="Sohbet için doküman seç">
          <p>
            {scope.length
              ? `Sorunu yaz: seçili ${scope.length} dokümanda aranır. Yalnız biriyle konuşmak istersen seç:`
              : "Sormak istediğin dokümanı seç:"}
          </p>
          <div>
            {ready.slice(0, 4).map((d) => {
              const { icon: Icon } = kindInfo(d.kind);
              return (
                <button
                  key={d.id}
                  type="button"
                  className="suggestion-card"
                  onClick={() => onScope([d.id])}
                >
                  <Icon size={16} aria-hidden />
                  <span>{d.filename}</span>
                </button>
              );
            })}
          </div>
        </section>
      ) : scope.length ? (
        <section className="suggestions" aria-label="Önerilen sorular">
          {SUGGESTIONS.map(({ icon: Icon, text }) => (
            <button
              key={text}
              type="button"
              className="suggestion-card"
              onClick={() => onAsk(text)}
            >
              <Icon size={16} aria-hidden />
              <span>{text}</span>
            </button>
          ))}
        </section>
      ) : null}
    </div>
  );
}

const STEPS: {
  key: Stage["step"];
  label: (found: number, reached: boolean) => string;
}[] = [
  { key: "search", label: () => "Aranıyor" },
  {
    key: "found",
    label: (found, reached) =>
      !reached
        ? "Parçalar"
        : found
          ? `${found} parça bulundu`
          : "Kaynak kullanılmadı",
  },
  { key: "writing", label: () => "Yazıyor" },
];

/** Akış durumu adım adım (F12.4): Aranıyor → N parça bulundu → Yazıyor. */
export function StreamSteps({ stage }: { stage: Stage | null }) {
  if (!stage) return null;
  const current = STEPS.findIndex((s) => s.key === stage.step);
  return (
    <ol className="stream-steps" aria-label="Cevap durumu">
      {STEPS.map((step, i) => (
        <li
          key={step.key}
          data-state={i < current ? "done" : i === current ? "active" : "todo"}
          aria-current={i === current ? "step" : undefined}
        >
          {step.label(stage.found, i <= current)}
        </li>
      ))}
    </ol>
  );
}
