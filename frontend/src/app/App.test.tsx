import { expect, it } from "vitest";
import { renderToStaticMarkup } from "react-dom/server";
import { App } from "./App";
import { MemoryRouter } from "react-router-dom";

it("Türkçe uygulama başlığını gösterir", () => {
  for (const [url, title] of [
    ["/chat/abc", "Sohbet"],
    ["/documents/pdf", "Dokümanlar"],
    ["/lab", "Laboratuvar"],
  ]) {
    const html = renderToStaticMarkup(
      <MemoryRouter initialEntries={[url]}>
        <App />
      </MemoryRouter>,
    );
    expect(html).toMatch(new RegExp("<h1[^>]*>" + title + "</h1>"));
    expect(html).toContain("Akıllı Doküman Analizi");
  }
});
