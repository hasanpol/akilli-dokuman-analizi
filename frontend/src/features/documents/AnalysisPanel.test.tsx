// @vitest-environment jsdom
import { afterEach, expect, it, vi } from "vitest";
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { AnalysisPanel, splitSections } from "./AnalysisPanel";
import { streamAnalysis } from "@/lib/sse";
import { request } from "@/lib/api";

vi.mock("@/lib/sse", () => ({ streamAnalysis: vi.fn() }));
vi.mock("@/lib/api", () => ({ request: vi.fn() }));
afterEach(() => {
  cleanup();
  vi.resetAllMocks();
});

const analysis = {
  document_id: "d",
  model_id: "ministral-3b",
  content: "## Özet\nRapor metni (s. 5).\n\n- Ceza *(s. 45)*",
  prompt_version: "doc_report@v1",
  created_at: "2026-12-13T10:00:00Z",
  metrics: { duration_ms: 4200 },
};
function setup(onPage = vi.fn(), prefetching = false) {
  render(
    <QueryClientProvider client={new QueryClient()}>
      <AnalysisPanel documentId="d" onPage={onPage} prefetching={prefetching} />
    </QueryClientProvider>,
  );
  return onPage;
}

it("analizi akıtır, saklar ve (s. N) sayfaya götürür", async () => {
  vi.mocked(request).mockResolvedValue(null);
  vi.mocked(streamAnalysis).mockImplementation(async function* () {
    yield { type: "status", message: "Sayfa 1–3 okunuyor (1 / 2)", ratio: 0 };
    yield { type: "token", text: "## Özet\n" };
    yield { type: "done", analysis, cached: false };
  });
  const onPage = setup();
  await screen.findByText(/Dokümanın tamamı okunur/);
  fireEvent.click(screen.getByRole("button", { name: /Analizi oluştur/ }));
  fireEvent.click(
    await screen.findByRole("button", { name: "Sayfa 5 önizlemesini aç" }),
  );
  expect(onPage).toHaveBeenCalledWith(5);
  fireEvent.click(
    screen.getByRole("button", { name: "Sayfa 45 önizlemesini aç" }),
  );
  expect(onPage).toHaveBeenCalledWith(45);
  expect(screen.getByRole("button", { name: /Yeniden oluştur/ })).toBeTruthy();
  expect(screen.getByText(/4,2 sn/)).toBeTruthy();
  const [id, body] = vi.mocked(streamAnalysis).mock.calls[0];
  expect(id).toBe("d");
  expect(body.force).toBe(false);
});

it("saklı rapor varsa yeniden oluşturma force ile gider", async () => {
  vi.mocked(request).mockResolvedValue(analysis);
  vi.mocked(streamAnalysis).mockImplementation(async function* () {
    yield { type: "done", analysis, cached: false };
  });
  setup();
  fireEvent.click(
    await screen.findByRole("button", { name: /Yeniden oluştur/ }),
  );
  expect(vi.mocked(streamAnalysis).mock.calls[0][1].force).toBe(true);
});

it("hata olayını gösterir", async () => {
  vi.mocked(request).mockResolvedValue(null);
  vi.mocked(streamAnalysis).mockImplementation(async function* () {
    yield {
      type: "error",
      code: "PROVIDER_ERROR",
      message: "Model cevap vermedi.",
      message_id: null,
    };
  });
  setup();
  await screen.findByText(/Dokümanın tamamı okunur/);
  fireEvent.click(screen.getByRole("button", { name: /Analizi oluştur/ }));
  expect((await screen.findByRole("alert")).textContent).toContain(
    "Model cevap vermedi.",
  );
});

it("arka planda hazırlanan analizi bildirir (F11.5)", async () => {
  vi.mocked(request).mockResolvedValue(null);
  setup(vi.fn(), true);
  expect(await screen.findByText(/arka planda hazırlanıyor/)).toBeTruthy();
  expect(screen.queryByText(/Dokümanın tamamı okunur/)).toBeNull();
});

it("rapor başlıklarına göre bölüm kartlarına ayrılır (F12.5)", () => {
  const parts = splitSections(
    "Giriş\n## Özet\nKısa (s. 1).\n## **Ana konular**\n- Madde (s. 2)\n",
  );
  expect(parts.map((p) => p.title)).toEqual(["", "Özet", "Ana konular"]);
  expect(parts[2].body).toContain("Madde (s. 2)");
});
