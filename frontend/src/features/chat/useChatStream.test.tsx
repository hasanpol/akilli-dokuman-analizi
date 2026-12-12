// @vitest-environment jsdom
import { expect, it, vi } from "vitest";
import { renderHook, act, waitFor } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import type { ReactNode } from "react";
import { useChatStream } from "./useChatStream";
let signal: AbortSignal;
vi.mock("@/lib/sse", () => ({
  sendMessage: async function* (_id: string, _body: unknown, s: AbortSignal) {
    signal = s;
    yield { type: "token", text: "Cevap" };
    await new Promise<void>((resolve) =>
      s.addEventListener("abort", () => resolve()),
    );
  },
}));
it("Durdur aynı olay turunda isteği iptal eder", async () => {
  const client = new QueryClient();
  const { result } = renderHook(() => useChatStream("c"), {
    wrapper: ({ children }: { children: ReactNode }) => (
      <QueryClientProvider client={client}>{children}</QueryClientProvider>
    ),
  });
  act(() => {
    void result.current.send("Soru");
  });
  await waitFor(() => expect(result.current.pending[1]?.content).toBe("Cevap"));
  const start = performance.now();
  act(() => result.current.stop());
  expect(signal.aborted).toBe(true);
  expect(performance.now() - start).toBeLessThan(300);
  expect(result.current.busy).toBe(false);
});
