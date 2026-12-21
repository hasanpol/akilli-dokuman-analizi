import { FileUp } from "lucide-react";
import { AnalysisMark } from "@/components/ui/AnalysisMark";
import type { DocumentInfo } from "@/components/layout/sidebarData";
import { FORMAT_HINT } from "@/lib/formats";
import type { Stage } from "./useChatStream";

/**
 * Boş sohbet ekranı (F12.4, F15.2): karşılama yazısı; kütüphane boşsa altında büyük bir bırakma
 * alanı. Kapsam yazı kutusunun üstündeki çiplerden seçilir, burada ayrıca öneri gösterilmez.
 */
export function EmptyChat({
  documents,
  onPick,
}: {
  documents: DocumentInfo[] | undefined;
  onPick: () => void;
}) {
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
      {documents && !documents.length && (
        <button type="button" className="drop-zone" onClick={onPick}>
          <FileUp size={30} aria-hidden />
          <strong>Dosyanı buraya bırak ya da seç</strong>
          <small>{FORMAT_HINT}</small>
        </button>
      )}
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
