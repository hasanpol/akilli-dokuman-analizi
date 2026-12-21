import { useEffect, useRef, type ReactNode } from "react";

/** Bir ayrıntı açılıp kapanırken yukarı haber verir (sohbet, otomatik takibi bırakır). */
export const DISCLOSURE_EVENT = "ada:disclosure";

/**
 * Yumuşak açılan ayrıntı alanı (F15.4). Yükseklik ölçülmez: CSS grid satırı 0fr → 1fr geçer.
 * Kapalıyken içerik `inert` ve `aria-hidden`'dır; Tab ve ekran okuyucu girmez. Açma düğmesi
 * çağıranındır (`aria-expanded`, `aria-controls={id}`). Açılınca alan görünür yere getirilir.
 */
export function Disclosure({
  id,
  open,
  children,
}: {
  id: string;
  open: boolean;
  children: ReactNode;
}) {
  const root = useRef<HTMLDivElement>(null);
  const previous = useRef(open);
  useEffect(() => {
    const el = root.current;
    if (!el || previous.current === open) return;
    previous.current = open;
    el.dispatchEvent(new Event(DISCLOSURE_EVENT, { bubbles: true }));
    if (!open) return;
    // Yükseklik geçişi bitince: sığıyorsa tamamı, sığmıyorsa başı görünsün.
    const timer = setTimeout(() => {
      const box = el.closest(".page-scroll")?.clientHeight ?? 0;
      const still = window.matchMedia?.(
        "(prefers-reduced-motion: reduce)",
      ).matches;
      el.scrollIntoView?.({
        block: el.offsetHeight > box * 0.7 ? "start" : "nearest",
        behavior: still ? "auto" : "smooth",
      });
    }, 280);
    return () => clearTimeout(timer);
  }, [open]);
  return (
    <div
      ref={root}
      id={id}
      className="disclosure"
      data-open={open}
      inert={!open}
      aria-hidden={!open}
    >
      <div>{children}</div>
    </div>
  );
}
