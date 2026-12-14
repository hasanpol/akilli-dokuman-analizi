// @vitest-environment jsdom
import { afterEach, expect, it, vi } from "vitest";
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { MemoryRouter, Route, Routes, useLocation } from "react-router-dom";
import { CommandPalette } from "./CommandPalette";

vi.mock("./sidebarData", () => ({
  useList: (name: string) => ({
    data:
      name === "conversations"
        ? [{ id: "c1", title: "İzin süreleri" }]
        : [{ id: "d1", filename: "kanun.pdf" }],
  }),
}));
afterEach(cleanup);

function Where() {
  return <p data-testid="where">{useLocation().pathname}</p>;
}

function setup() {
  render(
    <MemoryRouter initialEntries={["/chat"]}>
      <CommandPalette />
      <Routes>
        <Route path="*" element={<Where />} />
      </Routes>
    </MemoryRouter>,
  );
}

it("Ctrl+K paleti açar; yazınca süzer, Enter seçileni açar (F12.7)", () => {
  setup();
  expect(screen.queryByRole("combobox")).toBeNull();
  fireEvent.keyDown(window, { key: "k", ctrlKey: true });
  const input = screen.getByRole("combobox");
  fireEvent.change(input, { target: { value: "kanun" } });
  expect(screen.getAllByRole("option")).toHaveLength(1);
  fireEvent.keyDown(input, { key: "Enter" });
  expect(screen.getByTestId("where").textContent).toBe("/documents/d1");
  expect(screen.queryByRole("combobox")).toBeNull();
});

it("aksan ve büyük harf gözetmez; ↓ ile sonraki seçilir", () => {
  setup();
  fireEvent.keyDown(window, { key: "k", ctrlKey: true });
  const input = screen.getByRole("combobox");
  fireEvent.change(input, { target: { value: "IZIN" } });
  expect(screen.getByRole("option").textContent).toContain("İzin süreleri");
  fireEvent.change(input, { target: { value: "" } });
  fireEvent.keyDown(input, { key: "ArrowDown" });
  expect(screen.getAllByRole("option")[1].getAttribute("aria-selected")).toBe(
    "true",
  );
  fireEvent.keyDown(input, { key: "Escape" });
  expect(screen.queryByRole("combobox")).toBeNull();
});
