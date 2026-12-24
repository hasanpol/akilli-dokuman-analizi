import type { LucideIcon } from "lucide-react";
import { GlassLens } from "../liquid-glass/glass-lens";

export interface SegmentedOption<T extends string> {
  value: T;
  label: string;
  /** Fareyle üzerine gelince çıkan açıklama. */
  title?: string;
  icon?: LucideIcon;
}

/**
 * Cam segmentli kontrol (F15.2). Seçim değişince satıcının merceği (`GlassLens`, topbar'daki
 * ile aynı; ortak WebGL bağlamını kullanır) eski seçenekten yenisine akar. WebGL yoksa ya da
 * hareket azaltma açıksa bakır kapsül yerinde değişir.
 *
 * Hazır `GlassTabs` yerine mercek doğrudan kullanılır: burada kapalı durum ve seçenek başına
 * ipucu gerekiyor. Klavye: grupta tek sekme durağı vardır, seçenekler arasında ok tuşları.
 */
export function Segmented<T extends string>({
  label,
  options,
  value,
  onChange,
  disabled = false,
}: {
  label: string;
  options: readonly SegmentedOption<T>[];
  value: T;
  onChange: (value: T) => void;
  disabled?: boolean;
}) {
  return (
    <div
      className="segmented"
      role="radiogroup"
      aria-label={label}
      aria-disabled={disabled || undefined}
      data-glass-host=""
    >
      <GlassLens value={value} orientation="horizontal" disabled={disabled} />
      {options.map((o, i) => (
        <button
          key={o.value}
          type="button"
          role="radio"
          aria-checked={value === o.value}
          tabIndex={value === o.value ? 0 : -1}
          disabled={disabled}
          title={o.title}
          onClick={() => onChange(o.value)}
          onKeyDown={(e) => {
            const step =
              e.key === "ArrowRight" || e.key === "ArrowDown"
                ? 1
                : e.key === "ArrowLeft" || e.key === "ArrowUp"
                  ? -1
                  : 0;
            if (!step) return;
            e.preventDefault();
            const next = options[(i + step + options.length) % options.length];
            onChange(next.value);
            const buttons =
              e.currentTarget.parentElement?.querySelectorAll<HTMLButtonElement>(
                '[role="radio"]',
              );
            buttons?.[options.indexOf(next)]?.focus();
          }}
        >
          {value === o.value && (
            <span
              aria-hidden
              data-glass-highlight=""
              className="segmented__thumb"
            />
          )}
          <span className="segmented__label">
            {o.icon && <o.icon size={14} aria-hidden />}
            {o.label}
          </span>
        </button>
      ))}
    </div>
  );
}
