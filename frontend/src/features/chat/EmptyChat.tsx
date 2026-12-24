import { FileUp } from "lucide-react";
import type { DocumentInfo } from "@/components/layout/sidebarData";
import { FORMAT_HINT } from "@/lib/formats";
import { LOGO } from "@/lib/brand";
import { strings } from "@/lib/strings";
import type { Stage } from "./useChatStream";

/**
 * Boş sohbet ekranı (F12.4, F15.2): logo ve karşılama yazısı; kütüphane boşsa altında büyük bir bırakma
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
      <img
        className="chat-empty__logo"
        src={LOGO}
        alt={strings.brand}
        width={1188}
        height={606}
      />
      <div className="chat-empty__text">
        <h2>{strings.tagline}</h2>
        <p>{strings.promise}</p>
      </div>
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
