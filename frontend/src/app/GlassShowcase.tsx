import { useState } from "react";
import type { CSSProperties } from "react";
import { Surface, Temperature } from "@/components/ui/Glass";

export default function GlassShowcase() {
  const [temperature, setTemperature] = useState(0.3);
  const colors = [
    "brand-50",
    ...Array.from({ length: 9 }, (_, i) => "brand-" + (i + 1) * 100),
    "success",
    "warning",
    "error",
    "info",
    "ink",
    "muted",
    "surface",
    "line",
    "base",
  ];
  return (
    <main className="showcase">
      <h1>Cam bileşenleri</h1>
      <h2>Renk paleti</h2>
      <div className="swatches">
        {colors.map((c) => (
          <span
            key={c}
            style={{ "--swatch": "var(--" + c + ")" } as CSSProperties}
          >
            {c}
          </span>
        ))}
      </div>
      <p>Inter Variable · 0123456789 · İstanbul, Çukurova</p>
      <p>Köşeler 12 / 16 / 24 px · Izgara 4 px · Hareket 150 / 200 / 240 ms</p>
      <p>
        Katmanlar · Fotoğraf → İçerik → Topbar → Sidebar → Composer → Popover →
        Dialog → Toast
      </p>
      <Surface className="my-4 p-6">
        <h2>Cam yüzey</h2>
      </Surface>
      <Surface className="p-6">
        <Temperature value={temperature} onChange={setTemperature} />
      </Surface>
    </main>
  );
}
