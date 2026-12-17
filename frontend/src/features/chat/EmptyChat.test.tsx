// @vitest-environment jsdom
import { afterEach, expect, it, vi } from "vitest";
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { EmptyChat, StreamSteps, SUGGESTIONS } from "./EmptyChat";
import type { DocumentInfo } from "@/components/layout/sidebarData";

afterEach(cleanup);
const doc = (id: string, filename: string) =>
  ({ id, filename, kind: "pdf", status: "ready" }) as unknown as DocumentInfo;

function setup(documents: DocumentInfo[], scope: string[]) {
  const handlers = { onScope: vi.fn(), onPick: vi.fn(), onAsk: vi.fn() };
  render(<EmptyChat documents={documents} scope={scope} {...handlers} />);
  return handlers;
}

it("kütüphane boşken büyük bırakma alanı dosya penceresini açar", () => {
  const { onPick } = setup([], []);
  fireEvent.click(screen.getByRole("button", { name: /Dosyanı buraya bırak/ }));
  expect(onPick).toHaveBeenCalledOnce();
});

it("kapsam boşken doküman seçtirir, seçince kapsam o doküman olur", () => {
  const { onScope } = setup([doc("a", "kanun.pdf")], []);
  fireEvent.click(screen.getByRole("button", { name: "kanun.pdf" }));
  expect(onScope).toHaveBeenCalledWith(["a"]);
});

it("kapsam doluyken öneri kartı soruyu olduğu gibi gönderir", () => {
  const { onAsk } = setup([doc("a", "kanun.pdf")], ["a"]);
  fireEvent.click(screen.getByRole("button", { name: SUGGESTIONS[0].text }));
  expect(onAsk).toHaveBeenCalledWith(SUGGESTIONS[0].text);
});

it("akış durumu adım adım: aranıyor → N parça bulundu → yazıyor", () => {
  const { rerender } = render(
    <StreamSteps stage={{ step: "search", found: 0 }} />,
  );
  expect(screen.getByText("Aranıyor").getAttribute("aria-current")).toBe(
    "step",
  );
  rerender(<StreamSteps stage={{ step: "found", found: 4 }} />);
  expect(screen.getByText("4 parça bulundu").getAttribute("aria-current")).toBe(
    "step",
  );
  expect(screen.getByText("Aranıyor").getAttribute("data-state")).toBe("done");
  rerender(<StreamSteps stage={{ step: "writing", found: 4 }} />);
  expect(screen.getByText("Yazıyor").getAttribute("aria-current")).toBe("step");
  rerender(<StreamSteps stage={null} />);
  expect(screen.queryByText("Yazıyor")).toBeNull();
});

it("birden çok doküman seçiliyken tek dokümana inmeyi önerir", () => {
  const { onScope } = setup(
    [doc("a", "kanun.pdf"), doc("b", "yonerge.pdf")],
    ["a", "b"],
  );
  expect(screen.getByText(/seçili 2 dokümanda aranır/)).toBeTruthy();
  fireEvent.click(screen.getByRole("button", { name: "yonerge.pdf" }));
  expect(onScope).toHaveBeenCalledWith(["b"]);
});
