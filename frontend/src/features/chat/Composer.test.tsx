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
import { DRAFT, useAutoScope } from "./autoScope";

vi.mock("@/components/ui/Glass", () => ({ Surface: "div" }));
vi.mock("@/lib/notifyError", () => ({ notifyError: vi.fn() }));
const fake = vi.hoisted(() => ({
  jobs: [] as Record<string, unknown>[],
  documents: [] as Record<string, unknown>[],
  request: vi.fn(),
}));
vi.mock("@/components/layout/sidebarData", () => ({
  useList: () => ({ data: fake.documents }),
  useJobs: () => ({ data: fake.jobs }),
}));
vi.mock("@/lib/api", () => ({ request: fake.request }));
afterEach(() => {
  cleanup();
  fake.jobs = [];
  fake.documents = [];
  useAutoScope.setState({ pending: [] });
});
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

it("cevap modu segmentli kontrolü tercihi değiştirir; genel sohbette kapalıdır", () => {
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
    (screen.getByRole("radio", { name: "Kaynağa sadık" }) as HTMLButtonElement)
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
  expect(
    screen
      .getByRole("radio", { name: "Kaynağa sadık" })
      .getAttribute("aria-checked"),
  ).toBe("true");
  fireEvent.click(screen.getByRole("radio", { name: "Yorumlu" }));
  expect(usePreferences.getState().mode).toBe("analysis");
  expect(
    screen.getByRole("radio", { name: "Yorumlu" }).getAttribute("aria-checked"),
  ).toBe("true");
  // Klavye: grupta tek sekme durağı, ok tuşları seçimi değiştirir (F12.7 erişilebilirlik).
  expect(
    screen
      .getByRole("radio", { name: "Kaynağa sadık" })
      .getAttribute("tabindex"),
  ).toBe("-1");
  fireEvent.keyDown(screen.getByRole("radio", { name: "Yorumlu" }), {
    key: "ArrowRight",
  });
  expect(usePreferences.getState().mode).toBe("strict");
  expect(document.activeElement).toBe(
    screen.getByRole("radio", { name: "Kaynağa sadık" }),
  );
});

it("yazı kutusundan yüklenen dosya bitince bu sohbete seçilir", async () => {
  fake.request.mockResolvedValue([{ id: "j1" }, { id: "j2" }]);
  const onScope = vi.fn();
  const { container } = render(
    <QueryClientProvider client={new QueryClient()}>
      <Composer
        busy={false}
        send={vi.fn()}
        stop={vi.fn()}
        scope={["eski"]}
        model="ministral-3b"
        onScope={onScope}
      />
    </QueryClientProvider>,
  );
  const picker = container.querySelector<HTMLInputElement>("input[type=file]")!;
  fireEvent.change(picker, {
    target: { files: [new File(["a"], "a.docx"), new File(["b"], "b.pdf")] },
  });
  await waitFor(() =>
    expect(useAutoScope.getState().pending).toEqual([
      { job: "j1", target: DRAFT },
      { job: "j2", target: DRAFT },
    ]),
  );
  expect(onScope).not.toHaveBeenCalled(); // işlenmeden seçilmez
});

it("biten işin dokümanı kapsama eklenir; aynı dosya zaten varsa o seçilir", () => {
  useAutoScope.setState({
    pending: [
      { job: "j1", target: "sohbet-1" },
      { job: "j2", target: "sohbet-1" },
      { job: "j3", target: "sohbet-1" },
      { job: "j4", target: "baska-sohbet" },
    ],
  });
  fake.jobs = [
    { id: "j1", status: "done", document_id: "d1", error_code: "" },
    {
      id: "j2",
      status: "failed",
      document_id: "d2",
      error_code: "DOCUMENT_EXISTS",
    },
    { id: "j3", status: "running", document_id: "d3", error_code: "" },
    { id: "j4", status: "done", document_id: "d4", error_code: "" },
  ];
  const onScope = vi.fn();
  render(
    <QueryClientProvider client={new QueryClient()}>
      <Composer
        busy={false}
        send={vi.fn()}
        stop={vi.fn()}
        scope={["eski"]}
        model="ministral-3b"
        onScope={onScope}
        conversationId="sohbet-1"
      />
    </QueryClientProvider>,
  );
  expect(onScope).toHaveBeenCalledExactlyOnceWith(["eski", "d1", "d2"]);
  expect(useAutoScope.getState().pending).toEqual([
    { job: "j3", target: "sohbet-1" },
    { job: "j4", target: "baska-sohbet" },
  ]);
});

it("kapsam yazı kutusunun üstünde çiptir, × ile çıkarılır; boşken ne olduğu yazar", () => {
  fake.documents = [
    { id: "a", filename: "kanun.pdf", kind: "pdf" },
    { id: "b", filename: "tablo.xlsx", kind: "xlsx" },
  ];
  const onScope = vi.fn();
  const { rerender } = render(
    <QueryClientProvider client={new QueryClient()}>
      <Composer
        busy={false}
        send={vi.fn()}
        stop={vi.fn()}
        scope={["a", "b"]}
        model="ministral-3b"
        onScope={onScope}
      />
    </QueryClientProvider>,
  );
  const group = screen.getByRole("group", { name: "Sohbet kapsamı" });
  expect(group.textContent).toContain("kanun.pdf");
  expect(group.textContent).toContain("tablo.xlsx");
  fireEvent.click(
    screen.getByRole("button", { name: "kanun.pdf kapsamdan çıkar" }),
  );
  expect(onScope).toHaveBeenCalledWith(["b"]);
  rerender(
    <QueryClientProvider client={new QueryClient()}>
      <Composer
        busy={false}
        send={vi.fn()}
        stop={vi.fn()}
        scope={[]}
        model="ministral-3b"
        onScope={onScope}
      />
    </QueryClientProvider>,
  );
  expect(screen.getByText(/Genel sohbet: doküman seçili değil/)).toBeTruthy();
});

it("çok doküman tek çipte toplanır; hepsi tek tıkla seçilir", () => {
  fake.documents = Array.from({ length: 6 }, (_, i) => ({
    id: "d" + i,
    filename: `belge${i}.pdf`,
    kind: "pdf",
    status: "ready",
  }));
  const ids = fake.documents.map((d) => d.id as string);
  const onScope = vi.fn();
  const view = (scope: string[]) => (
    <QueryClientProvider client={new QueryClient()}>
      <Composer
        busy={false}
        send={vi.fn()}
        stop={vi.fn()}
        scope={scope}
        model="ministral-8b"
        onScope={onScope}
      />
    </QueryClientProvider>
  );
  const { rerender } = render(view(ids));
  expect(screen.getByText("Bütün dokümanlar (6)")).toBeTruthy();
  rerender(view(ids.slice(0, 5)));
  expect(screen.getByText("5 doküman")).toBeTruthy();
  fireEvent.click(screen.getByText("Hepsini seç"));
  expect(onScope).toHaveBeenCalledWith(ids);
});
