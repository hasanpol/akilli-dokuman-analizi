import { afterEach, expect, it, vi } from "vitest";
import { request } from "./api";
import { readEvents, sendMessage } from "./sse";

afterEach(() => vi.unstubAllGlobals());
function stream(text: string) {
  const bytes = new TextEncoder().encode(text);
  return new ReadableStream<Uint8Array>({
    start(c) {
      for (const byte of bytes) c.enqueue(Uint8Array.of(byte));
      c.close();
    },
  });
}
async function collect<T>(iterable: AsyncIterable<T>) {
  const result: T[] = [];
  for await (const item of iterable) result.push(item);
  return result;
}
it("UTF-8, CRLF, yorum ve çok satırlı veri tek baytlık paketlerde okunur", async () => {
  const text =
    ': canlı\r\nevent: token\r\ndata: {"type":"token",\r\ndata: "text":"Çığ"}\r\n\r\n';
  expect(await collect(readEvents(stream(text)))).toEqual([
    { type: "token", text: "Çığ" },
  ]);
});
it("olay adı ve veri türü çelişirse akışı reddeder", async () => {
  await expect(
    collect(readEvents(stream('event: done\ndata: {"type":"token"}\n\n'))),
  ).rejects.toMatchObject({ code: "STREAM_INVALID" });
});
it("sunucunun Türkçe hatasını ve kodunu korur", async () => {
  vi.stubGlobal(
    "fetch",
    vi
      .fn()
      .mockResolvedValue(
        Response.json(
          { code: "PDF_ENCRYPTED", message: "Belge şifreli.", detail: "PDF" },
          { status: 422 },
        ),
      ),
  );
  await expect(request("/documents")).rejects.toMatchObject({
    code: "PDF_ENCRYPTED",
    message: "Belge şifreli.",
    detail: "PDF",
  });
});
it("POST akışına durdurma sinyalini geçirir, yarım cevabı bildirir", async () => {
  const fetch = vi.fn().mockResolvedValue(
    new Response(stream('data: {"type":"token","text":"A"}\n\n'), {
      headers: { "Content-Type": "text/event-stream" },
    }),
  );
  vi.stubGlobal("fetch", fetch);
  const { signal } = new AbortController();
  await expect(
    collect(sendMessage("a/b", { content: "Soru", mode: "strict" }, signal)),
  ).rejects.toMatchObject({ code: "STREAM_INTERRUPTED" });
  expect(fetch).toHaveBeenCalledWith(
    "/api/conversations/a%2Fb/messages",
    expect.objectContaining({ method: "POST", signal }),
  );
});
it("iptal edilen isteğin AbortError sonucunu ağ hatasına çevirmez", async () => {
  const controller = new AbortController();
  controller.abort();
  vi.stubGlobal("fetch", vi.fn().mockRejectedValue(controller.signal.reason));
  await expect(
    collect(
      sendMessage("a", { content: "Soru", mode: "strict" }, controller.signal),
    ),
  ).rejects.toMatchObject({ name: "AbortError" });
});
it("terminal hata olayından sonra akışı sonlandırır", async () => {
  vi.stubGlobal(
    "fetch",
    vi
      .fn()
      .mockResolvedValue(
        new Response(
          stream(
            'data: {"type":"error","message":"Model kapalı","code":"MODEL_UNAVAILABLE"}\r\r',
          ),
          { headers: { "Content-Type": "text/event-stream" } },
        ),
      ),
  );
  expect(
    await collect(
      sendMessage(
        "a",
        { content: "Soru", mode: "strict" },
        new AbortController().signal,
      ),
    ),
  ).toHaveLength(1);
});
