import { useEffect, useState, type RefObject } from "react";

export function scrollTracker(
  initial: number,
  hideAfter: number,
  showAfter: number,
) {
  let last = initial,
    distance = 0,
    hidden = false;
  return (position: number, user: boolean) => {
    const delta = position - last;
    last = position;
    if (position <= 8) {
      distance = 0;
      hidden = false;
    } else if (!user) distance = 0;
    else if (delta) {
      distance =
        Math.sign(delta) === Math.sign(distance) ? distance + delta : delta;
      if (distance > hideAfter) hidden = true;
      if (distance <= -showAfter) hidden = false;
    }
    return hidden;
  };
}

// Cevap akışı bu girişten kaydırır. Aynı karedeki kullanıcı girdisiyle karışmaz.
export function scrollToEnd(element: HTMLElement) {
  element.dispatchEvent(new Event("ada:auto-scroll"));
  element.scrollTop = element.scrollHeight;
}

export function useScrollDirection(
  ref: RefObject<HTMLElement | null>,
  route: string,
  { hideAfter = 24, showAfter = 4 } = {},
) {
  const [hidden, setHidden] = useState(false);
  useEffect(() => {
    const element = ref.current!;
    const track = scrollTracker(element.scrollTop, hideAfter, showAfter);
    let frame = 0,
      user = false;
    setHidden(false);
    const mark = () => {
      user = true;
    };
    const key = (e: KeyboardEvent) => {
      if (
        [
          "ArrowDown",
          "ArrowUp",
          "PageDown",
          "PageUp",
          "Home",
          "End",
          " ",
        ].includes(e.key)
      )
        mark();
    };
    const reset = () => {
      user = false;
      track(element.scrollTop, false);
    };
    const scroll = () => {
      if (!frame)
        frame = requestAnimationFrame(() => {
          frame = 0;
          setHidden(track(element.scrollTop, user));
        });
    };
    const listeners = new AbortController();
    const opts = { passive: true, signal: listeners.signal };
    for (const event of ["wheel", "touchmove", "pointerdown"])
      element.addEventListener(event, mark, opts);
    element.addEventListener("keydown", key, opts);
    element.addEventListener("scroll", scroll, opts);
    element.addEventListener(
      "scrollend",
      () => {
        setHidden(track(element.scrollTop, user));
        user = false;
      },
      opts,
    );
    element.addEventListener("ada:auto-scroll", reset, opts);
    return () => {
      listeners.abort();
      cancelAnimationFrame(frame);
    };
  }, [ref, route, hideAfter, showAfter]);
  return hidden;
}
