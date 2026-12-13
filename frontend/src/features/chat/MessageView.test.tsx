import { expect, it } from "vitest";
import { renderToStaticMarkup } from "react-dom/server";
import { MemoryRouter } from "react-router-dom";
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

it("doküman analizinde (s. N) o dokümanın sayfasına bağlanır", () => {
  const message: ChatMessage = {
    id: 2,
    role: "assistant",
    content:
      "## Özet\nKanun iş güvenliğini düzenler (s. 4).\n\n- Madde (s. 7, 9)",
    status: "answered",
    model_id: "ministral-3b",
    prompt_version: "doc_report@v1",
    search_query: "",
    metrics: {},
    created_at: "",
    sources: [
      {
        n: 1,
        document_id: "isg",
        filename: "kanun.docx",
        page: 1,
        chunk_id: "",
        score: null,
        text: "Dokümanın tamamı okundu (doküman analizi).",
      },
    ],
  };
  const html = renderToStaticMarkup(
    <MemoryRouter>
      <MessageView message={message} />
    </MemoryRouter>,
  );
  expect(html).toContain("/api/documents/isg/file#page=4");
  expect(html).toContain("/api/documents/isg/file#page=7");
  expect(html).toContain("Analiz edilen dokümanlar");
});

it("kod çitine sarılmış cevap terminal kutusu değil, düz yazı olarak çizilir", () => {
  const message: ChatMessage = {
    id: 3,
    role: "assistant",
    content:
      "```markdown\n# **Kondanser Rehberi**\n\n## Özet\nKondanser buharı yoğuşturur (s. 1).\n```",
    status: "answered",
    model_id: "ministral-8b",
    prompt_version: "doc_report@v1",
    search_query: "",
    metrics: {},
    created_at: "",
    sources: [],
  };
  const html = renderToStaticMarkup(<MessageView message={message} />);
  expect(html).not.toContain("<pre");
  expect(html).not.toContain("<code");
  expect(html).toContain("<h1><strong>Kondanser Rehberi</strong></h1>");
  expect(html).toContain("<h2>Özet</h2>");
});
