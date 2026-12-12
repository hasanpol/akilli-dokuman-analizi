import { expect, it } from "vitest";
import { renderToStaticMarkup } from "react-dom/server";
import { MessageView } from "./MessageView";
import type { ChatMessage } from "./types";
it.each([
  ["not_found", "Kapsamı genişlet"],
  ["stopped", "Üretim durduruldu"],
  ["error", "Cevap tamamlanamadı"],
])("%s durumu açıklanır", (status, text) => {
  const message: ChatMessage = {
    id: 1,
    role: "assistant",
    status,
    content: "",
    sources: [],
    metrics: {},
    model_id: "",
    prompt_version: "",
    search_query: "",
    created_at: "",
  };
  expect(renderToStaticMarkup(<MessageView message={message} />)).toContain(
    text,
  );
});
