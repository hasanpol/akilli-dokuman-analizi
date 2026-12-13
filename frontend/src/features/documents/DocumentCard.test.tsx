// @vitest-environment jsdom
import { afterEach, expect, it, vi } from "vitest";
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { DocumentCard } from "./DocumentCard";
import type { DocumentInfo } from "@/components/layout/sidebarData";

afterEach(cleanup);
const doc = (analysis_state: string) =>
  ({
    id: "abc",
    filename: "kanun.pdf",
    kind: "pdf",
    page_count: 28,
    chunk_count: 168,
    ocr_pages: 0,
    stale: false,
    status: "ready",
    analysis_state,
  }) as unknown as DocumentInfo;

function setup(state: string) {
  const onChat = vi.fn();
  render(
    <MemoryRouter>
      <DocumentCard doc={doc(state)} onChat={onChat} onDelete={vi.fn()} />
    </MemoryRouter>,
  );
  return onChat;
}

it("kart küçük resim, analiz rozeti ve birincil eylem 'Sohbete başla' gösterir", () => {
  const onChat = setup("ready");
  expect(document.querySelector("img")?.getAttribute("src")).toBe(
    "/api/documents/abc/thumbnail",
  );
  expect(screen.getByText("Analiz hazır")).toBeTruthy();
  fireEvent.click(screen.getByRole("button", { name: /Sohbete başla/ }));
  expect(onChat).toHaveBeenCalledOnce();
});

it("önden analiz sürerken rozet 'hazırlanıyor', analiz yokken rozet yok", () => {
  setup("running");
  expect(screen.getByText("Analiz hazırlanıyor…")).toBeTruthy();
  cleanup();
  setup("none");
  expect(screen.queryByText(/Analiz hazır/)).toBeNull();
});
