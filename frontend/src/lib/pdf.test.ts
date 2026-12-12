// @vitest-environment jsdom
import { afterEach, expect, it, vi } from "vitest";
import { openPdf, pdfLinkHandler, pdfObjectUrl } from "./pdf";

afterEach(() => vi.unstubAllGlobals());

function stubPdf(ok = true) {
  const fetchMock = vi.fn(async () =>
    ok
      ? new Response(new Blob(["%PDF-1.7"]), { status: 200 })
      : new Response(
          JSON.stringify({
            code: "DOCUMENT_NOT_FOUND",
            message: "Doküman yok.",
          }),
          { status: 404 },
        ),
  );
  vi.stubGlobal("fetch", fetchMock);
  let counter = 0;
  vi.stubGlobal("URL", {
    ...URL,
    createObjectURL: vi.fn(() => "blob:test/" + ++counter),
  });
  return fetchMock;
}

it("aynı doküman PDF'i bir kez indirilir ve blob adresi döner", async () => {
  const fetchMock = stubPdf();
  const first = await pdfObjectUrl("tekrar1");
  const second = await pdfObjectUrl("tekrar1");
  expect(first).toBe(second);
  expect(first.startsWith("blob:")).toBe(true);
  expect(fetchMock).toHaveBeenCalledTimes(1);
  expect(fetchMock).toHaveBeenCalledWith("/api/documents/tekrar1/file", {});
});

it("sekme tıklama anında açılır, PDF gelince istenen sayfaya gider", async () => {
  stubPdf();
  const tab = { location: { href: "" }, close: vi.fn() };
  const open = vi.fn(() => tab);
  vi.stubGlobal("open", open);
  openPdf("sayfa1", 8, vi.fn());
  expect(open).toHaveBeenCalledWith("", "_blank"); // beklemeden, tıklamayla aynı anda
  await vi.waitFor(() => expect(tab.location.href).toMatch(/^blob:.*#page=8$/));
});

it("PDF alınamazsa boş sekme kapanır ve Türkçe hata bildirilir", async () => {
  stubPdf(false);
  const tab = { location: { href: "" }, close: vi.fn() };
  vi.stubGlobal(
    "open",
    vi.fn(() => tab),
  );
  const onError = vi.fn();
  openPdf("yok1", 1, onError);
  await vi.waitFor(() => expect(onError).toHaveBeenCalled());
  expect(tab.close).toHaveBeenCalled();
  expect((onError.mock.calls[0][0] as Error).message).toBe("Doküman yok.");
});

it("Ctrl ya da orta tık tarayıcıya bırakılır", () => {
  const open = vi.fn();
  vi.stubGlobal("open", open);
  const preventDefault = vi.fn();
  const base = {
    preventDefault,
    ctrlKey: false,
    metaKey: false,
    shiftKey: false,
  };
  pdfLinkHandler("x", 1, vi.fn())({ ...base, button: 1 });
  pdfLinkHandler("x", 1, vi.fn())({ ...base, button: 0, ctrlKey: true });
  expect(preventDefault).not.toHaveBeenCalled();
  expect(open).not.toHaveBeenCalled();
});
