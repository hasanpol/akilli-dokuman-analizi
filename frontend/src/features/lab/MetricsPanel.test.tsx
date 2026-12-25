import { expect, it } from "vitest";
import { renderToStaticMarkup } from "react-dom/server";
import { MetricsPanel, experimentPoints } from "./MetricsPanel";
import { sharedChunkColors } from "./LabPage";

it("deney satırları grafiğe girer: aynı etiketin son ölçümü, virgüllü ondalık", () => {
  const columns = ["tarih", "etiket", "recall@1", "recall@4"];
  const rows = [
    ["2026-12-12", "a", "0,70", "0,95"],
    ["2026-12-13", "b", "0,72", "0,96"],
    ["2026-12-14", "a", "0,71", "0,94"],
    ["2026-12-14", "eksik", "", ""],
  ];
  const points = experimentPoints(columns, rows);
  expect(points.map((p) => p.label)).toEqual(["a", "b"]);
  expect(points[0].r1).toBe(0.71);
  const html = renderToStaticMarkup(<MetricsPanel points={points} />);
  expect(html).toContain("Kalite kapıları");
  expect(html).toContain("Recall@4");
  expect(html).toContain("H8");
  expect(html).not.toMatch(/\bv1\b/);
});

it("birden çok yöntemin bulduğu parça her sütunda aynı renk alır", () => {
  const colors = sharedChunkColors([
    { hits: [{ chunk_id: "x" }, { chunk_id: "y" }] },
    { hits: [{ chunk_id: "x" }, { chunk_id: "z" }] },
  ]);
  expect(colors.has("x")).toBe(true);
  expect(colors.has("y")).toBe(false);
  expect(colors.size).toBe(1);
});
