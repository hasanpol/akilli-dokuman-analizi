import { ApiError, fetchApi, json } from "./api";
import type { components } from "@/types/api.gen";

type Schemas = components["schemas"];
export type ChatEvent = Schemas[
  | "StatusEventData"
  | "MetaEventData"
  | "TokenEventData"
  | "DoneEventData"
  | "ErrorEventData"];
const invalid = () =>
  new ApiError("STREAM_INVALID", "Sunucudan geçersiz bir akış olayı geldi.");

// Satır sonu veya bir Türkçe harfin baytları iki farklı ağ paketine düşebilir.
export async function* readEvents(
  body: ReadableStream<Uint8Array>,
): AsyncGenerator<ChatEvent> {
  const reader = body.getReader();
  const decoder = new TextDecoder();
  let buffer = "",
    eventName = "";
  let data: string[] = [];
  try {
    while (true) {
      const chunk = await reader.read();
      buffer += decoder.decode(chunk.value, { stream: !chunk.done });
      let start = 0;
      for (let i = 0; i < buffer.length; i++) {
        const ch = buffer[i];
        if (ch !== "\n" && ch !== "\r") continue;
        if (ch === "\r" && i + 1 === buffer.length && !chunk.done) break;
        const line = buffer.slice(start, i);
        if (ch === "\r" && buffer[i + 1] === "\n") i++;
        start = i + 1;
        if (!line) {
          if (data.length) {
            let event;
            try {
              event = JSON.parse(data.join("\n"));
            } catch {
              throw invalid();
            }
            if (
              !event ||
              !["status", "meta", "token", "done", "error"].includes(
                event.type,
              ) ||
              (eventName && eventName !== event.type)
            )
              throw invalid();
            yield event as ChatEvent;
          }
          data = [];
          eventName = "";
        } else {
          const colon = line.indexOf(":");
          const field = colon < 0 ? line : line.slice(0, colon);
          const value =
            colon < 0 ? "" : line.slice(colon + 1).replace(/^ /, "");
          if (field === "data") data.push(value);
          if (field === "event") eventName = value;
        }
      }
      buffer = buffer.slice(start);
      if (chunk.done) break;
    }
  } finally {
    try {
      await reader.cancel();
    } finally {
      reader.releaseLock();
    }
  }
}

export async function* sendMessage(
  id: string,
  message: Schemas["MessageCreate"],
  signal: AbortSignal,
) {
  const response = await fetchApi(
    "/conversations/" + encodeURIComponent(id) + "/messages",
    {
      ...json("POST", message),
      signal,
      headers: {
        "Content-Type": "application/json",
        Accept: "text/event-stream",
      },
    },
  );
  if (
    !response.body ||
    !response.headers.get("Content-Type")?.startsWith("text/event-stream")
  )
    throw invalid();
  for await (const event of readEvents(response.body)) {
    yield event;
    if (event.type === "done" || event.type === "error") return;
  }
  throw new ApiError(
    "STREAM_INTERRUPTED",
    "Cevap tamamlanmadan bağlantı kesildi.",
  );
}

export type AnalysisEvent = Schemas[
  | "AnalysisStatusData"
  | "TokenEventData"
  | "AnalysisDoneData"
  | "ErrorEventData"];

/** Doküman analizi akışı (F10.6): status… → token… → done (ya da error). */
export async function* streamAnalysis(
  documentId: string,
  body: Schemas["AnalysisCreate"],
  signal: AbortSignal,
): AsyncGenerator<AnalysisEvent> {
  const response = await fetchApi(
    "/documents/" + encodeURIComponent(documentId) + "/analysis",
    {
      ...json("POST", body),
      signal,
      headers: {
        "Content-Type": "application/json",
        Accept: "text/event-stream",
      },
    },
  );
  if (
    !response.body ||
    !response.headers.get("Content-Type")?.startsWith("text/event-stream")
  )
    throw invalid();
  for await (const event of readEvents(response.body)) {
    yield event as unknown as AnalysisEvent;
    if (event.type === "done" || event.type === "error") return;
  }
  throw new ApiError(
    "STREAM_INTERRUPTED",
    "Analiz tamamlanmadan bağlantı kesildi.",
  );
}
