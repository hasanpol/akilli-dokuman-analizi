import { useCallback, useEffect, useRef, useState } from "react";
import { scrollToEnd } from "@/hooks/useScrollDirection";
import { DISCLOSURE_EVENT } from "@/components/ui/Disclosure";

/** Sona bu kadar yakınken (px) sohbet "en altta" sayılır ve yeni metni izler. */
const NEAR_END = 100;

function distance(el: HTMLElement) {
  return el.scrollHeight - el.scrollTop - el.clientHeight;
}

/**
 * Akıllı kaydırma: en alttayken cevabı izler, kullanıcı yukarı çıkınca bırakır. İki şey
 * izlenir: mesajların boyu (cevap açılırken büyür) ve kaydırma kutusunun kendi boyu (yazı
 * kutusu çok satıra çıkınca kısalır). Kullanıcı bir ayrıntıyı açınca takip bırakılır; yoksa
 * açtığı yer ekranın dışına kayardı.
 */
export function useChatScroll(scroller: HTMLElement | null, revision: unknown) {
  const follow = useRef(true);
  const [away, setAway] = useState(false);
  useEffect(() => {
    if (!scroller) return;
    const check = () => {
      follow.current = distance(scroller) < NEAR_END;
      setAway(!follow.current);
    };
    const hold = () => {
      follow.current = false;
    };
    // Sekmeden dönünce AppShell eski konumu geri koyar (T6); ortadaysak sona çekme.
    if (scroller.scrollTop > 0) check();
    scroller.addEventListener("scroll", check, { passive: true });
    scroller.addEventListener(DISCLOSURE_EVENT, hold);
    return () => {
      scroller.removeEventListener("scroll", check);
      scroller.removeEventListener(DISCLOSURE_EVENT, hold);
    };
  }, [scroller]);
  useEffect(() => {
    if (follow.current && scroller) scrollToEnd(scroller);
  }, [scroller, revision]);
  useEffect(() => {
    const content = scroller?.firstElementChild;
    if (!scroller || !content || typeof ResizeObserver === "undefined") return;
    const observer = new ResizeObserver(() => {
      if (follow.current) scrollToEnd(scroller);
      else setAway(distance(scroller) >= NEAR_END);
    });
    observer.observe(content);
    observer.observe(scroller);
    return () => observer.disconnect();
  }, [scroller]);
  const bottom = useCallback(() => {
    follow.current = true;
    setAway(false);
    if (scroller) scrollToEnd(scroller);
  }, [scroller]);
  return { away, bottom };
}
