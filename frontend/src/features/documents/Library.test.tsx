// @vitest-environment jsdom
import { afterEach, expect, it, vi } from "vitest";
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { MemoryRouter, Route, Routes, useLocation } from "react-router-dom";
import { Library } from "./Library";

vi.mock("@/components/layout/sidebarData", () => ({
  useList: () => ({
    data: [
      {
        id: "doc1",
        filename: "kanun.pdf",
        kind: "pdf",
        page_count: 28,
        status: "ready",
        stale: false,
      },
    ],
  }),
  useJobs: () => ({ data: [] }),
}));
afterEach(cleanup);

function Where() {
  return <p data-testid="where">{useLocation().pathname}</p>;
}

it("kütüphane seçim değil gezinme listesidir: onay kutusu yok, satır dokümanı açar (F12.3)", () => {
  render(
    <QueryClientProvider client={new QueryClient()}>
      <MemoryRouter initialEntries={["/chat"]}>
        <Library />
        <Routes>
          <Route path="*" element={<Where />} />
        </Routes>
      </MemoryRouter>
    </QueryClientProvider>,
  );
  expect(screen.queryByRole("checkbox")).toBeNull();
  fireEvent.click(screen.getByTitle("Ayrıntıları aç"));
  expect(screen.getByTestId("where").textContent).toBe("/documents/doc1");
});

it("'Dosya ekle' başlığın yanındadır, kayan listenin dışında kalır (F15.3)", () => {
  render(
    <QueryClientProvider client={new QueryClient()}>
      <MemoryRouter>
        <Library />
      </MemoryRouter>
    </QueryClientProvider>,
  );
  const button = screen.getByRole("button", { name: "Dosya ekle" });
  expect(button.closest(".side-section__head")?.textContent).toContain(
    "Kütüphane",
  );
  expect(button.closest(".side-section__list")).toBeNull();
  expect(
    screen.getByTitle("Ayrıntıları aç").closest(".side-section__list"),
  ).toBeTruthy();
});
