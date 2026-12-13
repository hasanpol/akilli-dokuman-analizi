// @vitest-environment jsdom
import { afterEach, expect, it, vi } from "vitest";
import { act, cleanup, fireEvent, render, screen } from "@testing-library/react";
import { SourceViewer } from "./SourceViewer";
import { useSourceViewer, viewerLinkHandler } from "./viewerStore";

vi.mock("@/lib/pdf", () => ({
  pdfObjectUrl: vi.fn(() => Promise.resolve("blob:onizleme")),
}));

const sources = [
  {
    n: 1,
    document_id: "a",
    filename: "kanun.pdf",
    page: 3,
    text: "Birinci parça",
  },
  {
    n: 2,
    document_id: "b",
    filename: "rapor.docx",
    page: 7,
    text: "İkinci parça",
  },
];

afterEach(() => {
  cleanup();
  act(() => useSourceViewer.getState().close());
});

it("atıf tıklanınca panel doğru sayfada açılır, yeni sekme açılmaz", async () => {
  const open = vi.spyOn(window, "open");
  render(<SourceViewer />);
  const preventDefault = vi.fn();
  act(() =>
    viewerLinkHandler(
      sources,
      1,
    )({
      preventDefault,
      button: 0,
      ctrlKey: false,
      metaKey: false,
      shiftKey: false,
    }),
  );
  expect(preventDefault).toHaveBeenCalled();
  expect(open).not.toHaveBeenCalled();
  expect(screen.getByRole("dialog").getAttribute("aria-label")).toBe(
    "Kaynak: rapor.docx, sayfa 7",
  );
  expect(screen.getByText("İkinci parça")).toBeTruthy();
  const frame = await screen.findByTitle("rapor.docx, sayfa 7");
  expect(frame.getAttribute("src")).toBe("blob:onizleme#page=7");
});

it("kaynaklar arasında geçilir, Esc paneli kapatır", () => {
  render(<SourceViewer />);
  act(() => useSourceViewer.getState().open(sources, 0));
  expect(screen.getByText("Birinci parça")).toBeTruthy();
  fireEvent.click(screen.getByRole("button", { name: "[2]" }));
  expect(screen.getByText("İkinci parça")).toBeTruthy();
  fireEvent.keyDown(window, { key: "ArrowLeft" });
  expect(screen.getByText("Birinci parça")).toBeTruthy();
  fireEvent.keyDown(window, { key: "Escape" });
  expect(screen.queryByRole("dialog")).toBeNull();
});

it("Ctrl ile tıklama tarayıcıya kalır (yeni sekme)", () => {
  const preventDefault = vi.fn();
  viewerLinkHandler(
    sources,
    0,
  )({
    preventDefault,
    button: 0,
    ctrlKey: true,
    metaKey: false,
    shiftKey: false,
  });
  expect(preventDefault).not.toHaveBeenCalled();
  expect(useSourceViewer.getState().sources).toHaveLength(0);
});
