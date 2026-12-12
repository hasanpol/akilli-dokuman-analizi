import { useEffect, useRef, useState } from "react";

/**
 * Akan cevabı ekranda akıcı gösterir: token'lar parça parça gelse de metin her karede
 * birkaç harf açılır. Geride kalan kısım büyüdükçe hız artar, yani gösterim hiçbir zaman
 * cevabın çok gerisinde kalmaz. Akış bitince (active=false) metnin tamamı hemen görünür.
 * Hareketi azalt tercihi açıksa ya da tarayıcı kareleri desteklemiyorsa yumuşatma yapılmaz.
 */
export function useSmoothText(text: string, active: boolean): string {
  const enabled = active && canAnimate();
  const [shown, setShown] = useState(0);
  const target = useRef(text);
  target.current = text;
  useEffect(() => {
    if (!enabled) return;
    let frame = requestAnimationFrame(function tick() {
      setShown((count) => {
        const goal = target.current.length;
        if (count >= goal) return goal;
        // Kalanın onda biri, en az bir harf: kısa kuyrukta yavaş, uzun kuyrukta hızlı.
        let next = Math.min(
          goal,
          count + Math.max(1, Math.ceil((goal - count) / 10)),
        );
        // Emoji gibi iki parçalı karakterler ortadan bölünmesin.
        if (isHighSurrogate(target.current.charCodeAt(next - 1))) next += 1;
        return Math.min(goal, next);
      });
      frame = requestAnimationFrame(tick);
    });
    return () => cancelAnimationFrame(frame);
  }, [enabled]);
  return enabled ? text.slice(0, shown) : text;
}

function canAnimate(): boolean {
  if (typeof window === "undefined" || !window.requestAnimationFrame)
    return false;
  return !window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;
}

function isHighSurrogate(code: number): boolean {
  return code >= 0xd800 && code <= 0xdbff;
}
