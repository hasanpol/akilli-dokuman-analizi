// @vitest-environment jsdom
import { afterEach, expect, it, vi } from "vitest";
import { act, cleanup, renderHook, waitFor } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import type { ReactNode } from "react";
import { useChatStream } from "./useChatStream";
import { sendMessage } from "@/lib/sse";
vi.mock("@/lib/sse", () => ({ sendMessage: vi.fn() }));
afterEach(() => {
  cleanup();
  vi.resetAllMocks();
});
function setup() {
  const client = new QueryClient();
  const invalidate = vi.spyOn(client, "invalidateQueries");
  const wrapper = ({ children }: { children: ReactNode }) => (
    <QueryClientProvider client={client}>{children}</QueryClientProvider>
  );
  return {
    ...renderHook(() => useChatStream("test"), { wrapper }),
    invalidate,
  };
}
it("Durdur aynı olay turunda isteği iptal eder", async () => {
  let signal!: AbortSignal;
  vi.mocked(sendMessage).mockImplementation(async function* (_id, _body, s) {
    signal = s;
    yield { type: "token", text: "Cevap" };
    await new Promise<void>((resolve) =>
      s.addEventListener("abort", () => resolve()),
    );
  });
  const { result } = setup();
  let running!: Promise<false | undefined>;
  act(() => {
    running = result.current.send("Soru");
  });
  await waitFor(() => expect(result.current.pending[1]?.content).toBe("Cevap"));
  const start = performance.now();
  act(() => result.current.stop());
  expect(signal.aborted).toBe(true);
  expect(performance.now() - start).toBeLessThan(300);
  expect(result.current.busy).toBe(false);
  await act(() => running);
});
it("sunucunun Türkçe hata mesajını korur ve kalıcı sohbeti yeniden okur", async () => {
  vi.mocked(sendMessage).mockImplementation(async function* () {
    yield {
      type: "error",
      code: "MODEL_MISSING",
      message: "Model kurulu değil.",
      message_id: null,
    };
  });
  const { result, invalidate } = setup();
  await act(() => result.current.send("Soru"));
  expect(result.current.error).toBe("Model kurulu değil.");
  expect(result.current.busy).toBe(false);
  expect(invalidate).toHaveBeenCalledWith({
    queryKey: ["conversation", "test"],
  });
});
it("eşzamanlı ikinci gönderimi engeller", async () => {
  let finish!: () => void;
  const gate = new Promise<void>((resolve) => {
    finish = resolve;
  });
  vi.mocked(sendMessage).mockImplementation(async function* () {
    await gate;
    yield { type: "token", text: "Cevap" };
  });
  const { result } = setup();
  let first!: Promise<false | undefined>;
  act(() => {
    first = result.current.send("İlk");
  });
  await act(() => result.current.send("İkinci"));
  expect(sendMessage).toHaveBeenCalledTimes(1);
  await act(async () => {
    finish();
    await first;
  });
});
