// @vitest-environment jsdom
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { MemoryRouter } from "react-router-dom";
import { Sidebar } from "./Sidebar";

vi.mock("./sidebarData", async (original) => ({
  ...(await original<typeof import("./sidebarData")>()),
  useList: () => ({ data: [] }),
  useJobs: () => ({ data: [] }),
  useModels: () => ({
    data: [
      {
        id: "ministral-8b",
        label: "Ministral 8B · daha doğru",
        state: "ready",
      },
    ],
  }),
}));
beforeEach(() => {
  vi.stubGlobal("matchMedia", () => ({
    matches: false,
    addEventListener: () => {},
    removeEventListener: () => {},
  }));
});
afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

it("Ayarlar kapalı başlar ve seçili modeli gösterir; açılınca iki ayar da gelir (F15.7)", () => {
  render(
    <QueryClientProvider client={new QueryClient()}>
      <MemoryRouter>
        <Sidebar />
      </MemoryRouter>
    </QueryClientProvider>,
  );
  const toggle = screen.getByRole("button", { name: /Ayarlar/ });
  expect(toggle.getAttribute("aria-expanded")).toBe("false");
  expect(toggle.textContent).toContain("Ministral 8B");
  expect(screen.queryByText(/Yaratıcılık/)).toBeNull();
  fireEvent.click(toggle);
  expect(toggle.getAttribute("aria-expanded")).toBe("true");
  expect(screen.getByText(/Yaratıcılık/)).toBeTruthy();
  expect(screen.getByText("Model")).toBeTruthy();
  fireEvent.click(toggle);
  expect(screen.queryByText(/Yaratıcılık/)).toBeNull();
});
