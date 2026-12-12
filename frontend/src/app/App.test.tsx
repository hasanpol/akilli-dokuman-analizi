import { expect, it } from "vitest";
import { renderToStaticMarkup } from "react-dom/server";
import { App } from "./App";

it("Türkçe uygulama başlığını gösterir", () => {
  expect(renderToStaticMarkup(<App />)).toContain("Akıllı Doküman Analizi");
});
