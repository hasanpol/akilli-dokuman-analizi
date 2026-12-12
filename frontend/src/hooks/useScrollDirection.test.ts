import { expect, it } from "vitest";
import { scrollTracker, scrollToEnd } from "./useScrollDirection";

it("aşağı hareketi biriktirir, ilk 4 px yukarı harekette gösterir", () => {
  const track = scrollTracker(0, 24, 4);
  expect(track(12, true)).toBe(false);
  expect(track(24, true)).toBe(false);
  expect(track(25, true)).toBe(true);
  expect(track(22, true)).toBe(true);
  expect(track(21, true)).toBe(false);
});
it("en üstte görünür ve kullanıcı dışındaki ilerlemeyi saymaz", () => {
  const track = scrollTracker(0, 24, 4);
  expect(track(400, false)).toBe(false);
  expect(track(425, true)).toBe(true);
  expect(track(8, false)).toBe(false);
});
it("otomatik alta kaydırmadan önce kapsayıcıya haber verir", () => {
  const element = Object.assign(new EventTarget(), {
    scrollTop: 10,
    scrollHeight: 500,
  });
  let before = 0;
  element.addEventListener("ada:auto-scroll", () => {
    before = element.scrollTop;
  });
  scrollToEnd(element as HTMLElement);
  expect([before, element.scrollTop]).toEqual([10, 500]);
});
