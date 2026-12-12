// @vitest-environment jsdom
import { afterEach, expect, it, vi } from "vitest";
import { act, renderHook } from "@testing-library/react";
import { useSmoothText } from "./useSmoothText";

afterEach(() => vi.useRealTimers());

it("akarken metni kare kare açar ve sonunda tamamına ulaşır", () => {
  vi.useFakeTimers();
  const { result, rerender } = renderHook(
    ({ text, active }) => useSmoothText(text, active),
    { initialProps: { text: "İşverenin yükümlülükleri", active: true } },
  );
  expect(result.current).toBe("");
  act(() => void vi.advanceTimersByTime(20));
  expect(result.current.length).toBeGreaterThan(0);
  expect(result.current.length).toBeLessThan(24);
  act(() => void vi.advanceTimersByTime(2000));
  expect(result.current).toBe("İşverenin yükümlülükleri");
  // Yeni token gelince kaldığı yerden devam eder.
  rerender({ text: "İşverenin yükümlülükleri neler?", active: true });
  act(() => void vi.advanceTimersByTime(2000));
  expect(result.current).toBe("İşverenin yükümlülükleri neler?");
});

it("akış bitince ya da hiç yoksa metnin tamamı hemen görünür", () => {
  const { result, rerender } = renderHook(
    ({ text, active }) => useSmoothText(text, active),
    { initialProps: { text: "Kayıtlı cevap", active: false } },
  );
  expect(result.current).toBe("Kayıtlı cevap");
  rerender({ text: "Kayıtlı cevap", active: true });
  rerender({ text: "Kayıtlı cevap, tamamı", active: false });
  expect(result.current).toBe("Kayıtlı cevap, tamamı");
});
