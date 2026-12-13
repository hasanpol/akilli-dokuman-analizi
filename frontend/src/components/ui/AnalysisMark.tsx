import { useId } from "react";

/**
 * Akıllı Doküman Analizi işareti: cam bir belge, üzerinde inceleyen bir büyüteç ve küçük bir
 * parıltı. Renkler marka yeşilinden; üst yarıdaki beyaz geçiş cam yansımasıdır (liquid-glass ile
 * aynı dil). Parıltı yalnız hareket azaltma kapalıyken yavaşça yanıp söner (global.css).
 * Kimlikler `useId` ile üretilir: sayfada iki işaret olsa da degradeler karışmaz.
 */
export function AnalysisMark({ size = 20 }: { size?: number }) {
  const id = useId().replace(/:/g, "");
  const sheen = id + "-sheen";
  return (
    <svg
      className="analysis-mark"
      viewBox="0 0 24 24"
      width={size}
      height={size}
      aria-hidden
      focusable="false"
    >
      <defs>
        <linearGradient id={sheen} x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor="#fff" stopOpacity="0.55" />
          <stop offset="0.55" stopColor="#fff" stopOpacity="0" />
        </linearGradient>
      </defs>
      {/* belge gövdesi: yarı saydam cam */}
      <path
        d="M6.5 2.5h7L18.5 7.5v12a2 2 0 0 1-2 2h-10a2 2 0 0 1-2-2v-15a2 2 0 0 1 2-2z"
        fill="#daf4e2"
        fillOpacity="0.16"
        stroke="#a6e3bb"
        strokeWidth="1.4"
        strokeLinejoin="round"
      />
      <path
        d="M6.5 3.2h6.7l4.6 4.6v3.2H5.2V4.5a1.3 1.3 0 0 1 1.3-1.3z"
        fill={`url(#${sheen})`}
        opacity="0.5"
      />
      {/* kıvrık köşe ve satırlar */}
      <path
        d="M13.5 2.5V6.5a1 1 0 0 0 1 1h4"
        fill="none"
        stroke="#a6e3bb"
        strokeWidth="1.4"
        strokeLinejoin="round"
      />
      <path
        d="M7.5 10.5h6M7.5 13.5h3.5"
        stroke="#daf4e2"
        strokeOpacity="0.85"
        strokeWidth="1.4"
        strokeLinecap="round"
      />
      {/* büyüteç: belgeyi inceleyen analiz */}
      <circle
        cx="14.8"
        cy="16.2"
        r="3.1"
        fill="rgba(16, 28, 23, 0.82)"
        stroke="#85dfa8"
        strokeWidth="1.5"
      />
      <path
        d="M17.1 18.5l2.6 2.6"
        stroke="#85dfa8"
        strokeWidth="1.8"
        strokeLinecap="round"
      />
      {/* parıltı */}
      <path
        className="analysis-mark__spark"
        d="M20.5 1.8l.55 1.45 1.45.55-1.45.55-.55 1.45-.55-1.45-1.45-.55 1.45-.55z"
        fill="#effbf3"
      />
    </svg>
  );
}
