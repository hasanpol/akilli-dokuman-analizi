import { expect, it } from "vitest";
import { renderToStaticMarkup } from "react-dom/server";
import { MessageView } from "./MessageView";
import type { ChatMessage } from "./types";
it("atıf PDF sayfasına gider ve model metni HTML çalıştırmaz", () => {
  const message: ChatMessage = {
    id: 1,
    role: "assistant",
    content: "Cevap [1]. <script>alert(1)</script>",
    status: "answered",
    model_id: "ministral-3b",
    prompt_version: "v1",
    search_query: "soru",
    metrics: {},
    created_at: "",
    sources: [
      {
        n: 1,
        document_id: "doc",
        filename: "belge.pdf",
        page: 3,
        chunk_id: "c",
        score: 0.8,
        text: "Alıntı",
      },
    ],
  };
  const html = renderToStaticMarkup(<MessageView message={message} />);
  expect(html).toContain("/api/documents/doc/file#page=3");
  expect(html).toContain("Alıntı");
  expect(html).not.toContain("<script>");
});
