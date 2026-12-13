// @vitest-environment jsdom
import { afterEach, expect, it, vi } from "vitest";
import {
  cleanup,
  fireEvent,
  render,
  screen,
  waitFor,
} from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { Composer } from "./Composer";
import { usePreferences } from "@/app/preferences";

vi.mock("@/components/ui/Glass", () => ({ Surface: "div" }));
vi.mock("@/lib/notifyError", () => ({ notifyError: vi.fn() }));
vi.mock("@/components/layout/sidebarData", () => ({
  useList: () => ({ data: [] }),
}));
afterEach(cleanup);
function setup(busy = false) {
  const send = vi.fn().mockResolvedValue(undefined),
    stop = vi.fn();
  render(
    <QueryClientProvider client={new QueryClient()}>
      <Composer
        busy={busy}
        send={send}
        stop={stop}
        scope={[]}
        model="ministral-3b"
        onScope={vi.fn()}
      />
    </QueryClientProvider>,
  );
  return { send, stop, input: screen.getByRole("textbox") };
}
it("boş soru göndermez; Shift+Enter korur, Enter bir kez gönderir", async () => {
  const { send, input } = setup();
  fireEvent.change(input, { target: { value: "  " } });
  fireEvent.keyDown(input, { key: "Enter" });
  expect(send).not.toHaveBeenCalled();
  fireEvent.change(input, { target: { value: " Soru " } });
  fireEvent.keyDown(input, { key: "Enter", shiftKey: true });
  expect(send).not.toHaveBeenCalled();
  fireEvent.keyDown(input, { key: "Enter" });
  await waitFor(() => expect(send).toHaveBeenCalledExactlyOnceWith("Soru"));
});
it("üretim sırasında ikinci soru göndermez ve durdurmayı iletir", () => {
  const { send, stop, input } = setup(true);
  fireEvent.change(input, { target: { value: "Soru" } });
  fireEvent.keyDown(input, { key: "Enter" });
  expect(send).not.toHaveBeenCalled();
  fireEvent.click(screen.getByRole("button", { name: "Durdur" }));
  expect(stop).toHaveBeenCalledOnce();
});
it("backend kapalıysa yazılmış soruyu kaybetmez", async () => {
  const { send, input } = setup();
  send.mockRejectedValue(new Error("Sunucuya ulaşılamadı."));
  fireEvent.change(input, { target: { value: "Kaybolmasın" } });
  fireEvent.keyDown(input, { key: "Enter" });
  await waitFor(() => expect(send).toHaveBeenCalledOnce());
  expect((input as HTMLTextAreaElement).value).toBe("Kaybolmasın");
});

it("cevap modu düğmesi tercihi değiştirir; genel sohbette kapalıdır", () => {
  usePreferences.setState({ mode: "strict" });
  const { rerender } = render(
    <QueryClientProvider client={new QueryClient()}>
      <Composer
        busy={false}
        send={vi.fn()}
        stop={vi.fn()}
        scope={[]}
        model="ministral-3b"
        onScope={vi.fn()}
      />
    </QueryClientProvider>,
  );
  expect(
    (screen.getByRole("button", { name: /Kaynağa sadık/ }) as HTMLButtonElement)
      .disabled,
  ).toBe(true);
  rerender(
    <QueryClientProvider client={new QueryClient()}>
      <Composer
        busy={false}
        send={vi.fn()}
        stop={vi.fn()}
        scope={["doc"]}
        model="ministral-3b"
        onScope={vi.fn()}
      />
    </QueryClientProvider>,
  );
  const toggle = screen.getByRole("button", { name: /Kaynağa sadık/ });
  fireEvent.click(toggle);
  expect(usePreferences.getState().mode).toBe("analysis");
  expect(
    screen
      .getByRole("button", { name: /Yorumlu/ })
      .getAttribute("aria-pressed"),
  ).toBe("true");
});
