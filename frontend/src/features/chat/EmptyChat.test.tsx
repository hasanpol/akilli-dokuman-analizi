// @vitest-environment jsdom
import { afterEach, expect, it, vi } from "vitest";
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { EmptyChat, StreamSteps } from "./EmptyChat";
import type { DocumentInfo } from "@/components/layout/sidebarData";

afterEach(cleanup);
const doc = (id: string, filename: string) =>
  ({ id, filename, kind: "pdf", status: "ready" }) as unknown as DocumentInfo;

function setup(documents: DocumentInfo[]) {
  const onPick = vi.fn();
  render(<EmptyChat documents={documents} onPick={onPick} />);
  return { onPick };
}

it("kütüphane boşken büyük bırakma alanı dosya penceresini açar", () => {
  const { onPick } = setup([]);
  fireEvent.click(screen.getByRole("button", { name: /Dosyanı buraya bırak/ }));
  expect(onPick).toHaveBeenCalledOnce();
});

it("kütüphane doluyken yalnız logo ve karşılama yazısı görünür, öneri yoktur (F15.2)", () => {
  setup([doc("a", "kanun.pdf"), doc("b", "yonerge.pdf")]);
  expect(screen.getByRole("img", { name: "PÖL" })).toBeTruthy();
  expect(
    screen.getByRole("heading", { name: "Parçala · Özümse · Lafa dök" }),
  ).toBeTruthy();
  expect(
    screen.getByText("Belgelerin sende kalır, cevaplar PÖL'den gelir."),
  ).toBeTruthy();
  expect(screen.queryByRole("button")).toBeNull();
  expect(screen.queryByText(/kanun\.pdf|Sorunu yaz/)).toBeNull();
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
