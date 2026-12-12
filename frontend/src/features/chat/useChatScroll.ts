import { useEffect, useRef, useState, type RefObject } from "react";
import { scrollToEnd } from "@/hooks/useScrollDirection";
export function useChatScroll(
  ref: RefObject<HTMLElement | null>,
  revision: unknown,
) {
  const follow = useRef(true);
  const [away, setAway] = useState(false);
  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    const check = () => {
      follow.current = el.scrollHeight - el.scrollTop - el.clientHeight < 100;
      setAway(!follow.current);
    };
    el.addEventListener("scroll", check, { passive: true });
    return () => el.removeEventListener("scroll", check);
  }, [ref]);
  useEffect(() => {
    if (follow.current && ref.current) scrollToEnd(ref.current);
  }, [ref, revision]);
  function bottom() {
    follow.current = true;
    setAway(false);
    if (ref.current) scrollToEnd(ref.current);
  }
  return { away, bottom };
}
