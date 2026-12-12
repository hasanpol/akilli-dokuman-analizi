// @vitest-environment jsdom
import { afterEach, expect, it, vi } from "vitest";
import { cleanup, render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { ConversationList } from "./ConversationList";
afterEach(cleanup);
const row = {
  id: "a",
  title: "İSG araştırması",
  scope: [],
  model_id: "ministral-3b",
  created_at: new Date().toISOString(),
  updated_at: new Date().toISOString(),
};
it("Türkçe arama, tarih grubu ve etkin sohbet bağlantısı birlikte çalışır", () => {
  render(
    <MemoryRouter>
      <ConversationList
        rows={[row]}
        search="isg"
        active="a"
        busy={false}
        close={vi.fn()}
        rename={vi.fn()}
        remove={vi.fn()}
      />
    </MemoryRouter>,
  );
  expect(screen.getByText("Bugün")).toBeTruthy();
  expect(
    screen.getByRole("link", { name: row.title }).getAttribute("aria-current"),
  ).toBe("page");
  expect(screen.getByRole("link").getAttribute("href")).toBe("/chat/a");
});
it("arama eşleşmeyince eski sohbet satırını göstermez", () => {
  render(
    <MemoryRouter>
      <ConversationList
        rows={[row]}
        search="bulunmayan"
        busy={false}
        close={vi.fn()}
        rename={vi.fn()}
        remove={vi.fn()}
      />
    </MemoryRouter>,
  );
  expect(screen.queryByRole("link")).toBeNull();
  expect(screen.getByText("Eşleşen sohbet yok.")).toBeTruthy();
});
