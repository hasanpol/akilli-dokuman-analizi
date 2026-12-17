// @vitest-environment jsdom
import { expect, it } from "vitest";
import { fireEvent, render, screen } from "@testing-library/react";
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

const cited: ChatMessage = {
  id: 4,
  role: "assistant",
  content: "Deneme süresi iki aydır [1]. İzin 14 gündür [2].",
  status: "answered",
  model_id: "ministral-3b",
  prompt_version: "rag_chat@v1",
  search_query: "deneme süresi",
  metrics: { ttft_ms: 540, total_ms: 2300 },
  created_at: "",
  sources: [
    {
      n: 1,
      document_id: "a",
      filename: "yonetmelik.docx",
      page: 1,
      chunk_id: "a_0",
      score: 0.8,
      text: "Deneme süresi iki aydır.",
    },
    {
      n: 2,
      document_id: "b",
      filename: "tablo.xlsx",
      page: 2,
      chunk_id: "b_3",
      score: 0.4,
      text: "Kıdem: 1-5 yıl · İzin: 14 gün",
    },
  ],
};

it("kaynak kartları varsayılan görünür, kanıt şeridi model ve süreleri yazar", () => {
  const html = renderToStaticMarkup(
    <MessageView message={cited} modelName="Ministral 3B" />,
  );
  expect(html).toContain('class="source-card"');
  expect(html).toContain("yonetmelik.docx");
  expect(html).toContain("s. 2");
  expect(html).toContain('style="width:50%"'); // 0,4 / 0,8
  expect(html).toContain("Ministral 3B");
  expect(html).toContain("2 kaynak");
  expect(html).toContain("ilk token 0,5 sn");
  expect(html).toContain("toplam 2,3 sn");
  expect(html).not.toContain("<details open");
});

it("metindeki [n] ile n. kart karşılıklı parlar", () => {
  render(<MessageView message={cited} />);
  const card = screen.getByRole("link", { name: /Kaynak 2: tablo.xlsx/ });
  const mark = screen.getByRole("link", { name: "tablo.xlsx, sayfa 2" });
  fireEvent.focus(mark);
  expect(card.getAttribute("data-active")).toBe("true");
  fireEvent.blur(mark);
  expect(card.getAttribute("data-active")).toBeNull();
  fireEvent.mouseEnter(card);
  expect(mark.getAttribute("data-active")).toBe("true");
});

it("atıf yapılmayan parçalar katlanır, kaç kaynağın kullanıldığı yazılır", () => {
  const message = { ...cited, content: "İzin 14 gündür [2]." };
  render(<MessageView message={message} />);
  const folded = screen.getByText("Modele verilen diğer parçalar (1)");
  expect(folded.parentElement!.textContent).toContain("yonetmelik.docx");
  expect(folded.parentElement!.textContent).not.toContain("tablo.xlsx");
  expect(screen.getByText("2 parçadan 1 kaynak")).toBeTruthy();
});

it("dayanak bölümü hükmü ve değerlendirmeyi atıf bağlantılarıyla gösterir", () => {
  const html = renderToStaticMarkup(
    <MessageView
      message={{
        ...cited,
        metrics: { basis: { rule: "- 14 gün [2]", reasoning: "Süre açık." } },
      }}
    />,
  );
  expect(html).toContain("Dayanak: hüküm ve değerlendirme");
  expect(html).toContain("<strong>İlgili hüküm</strong>");
  expect(html).toContain("Süre açık.");
  expect(renderToStaticMarkup(<MessageView message={cited} />)).not.toContain(
    "Dayanak",
  );
});
