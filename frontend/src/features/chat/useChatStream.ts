import { useEffect, useRef, useState } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { sendMessage } from "@/lib/sse";
import { usePreferences } from "@/app/preferences";
import type { ChatMessage } from "./types";

export interface Stage {
  step: "search" | "found" | "writing";
  /** Bulunan kaynak parça sayısı (meta olayından). */
  found: number;
}

export function useChatStream(id?: string) {
  const client = useQueryClient();
  const controller = useRef<AbortController | null>(null);
  const [pending, setPending] = useState<ChatMessage[]>([]);
  const [busy, setBusy] = useState(false);
  const [status, setStatus] = useState("");
  // Adım adım akış durumu (F12.4): aranıyor → N parça bulundu → yazıyor.
  const [stage, setStage] = useState<Stage | null>(null);
  const [error, setError] = useState("");
  useEffect(
    () => () => {
      controller.current?.abort();
    },
    [id],
  );
  async function send(content: string, model?: string, scope?: string[]) {
    if (!id || controller.current) return;
    const abort = new AbortController();
    controller.current = abort;
    const base: ChatMessage = {
      id: -1,
      role: "user",
      content,
      status: "",
      model_id: model ?? "",
      prompt_version: "",
      search_query: "",
      sources: [],
      metrics: {},
      created_at: new Date().toISOString(),
    };
    let answer: ChatMessage = {
      ...base,
      id: -2,
      role: "assistant",
      content: "",
    };
    setPending([base, answer]);
    setBusy(true);
    setError("");
    setStatus("Cevap hazırlanıyor…");
    setStage({ step: "search", found: 0 });
    let failed = false;
    try {
      for await (const event of sendMessage(
        id,
        {
          content,
          model_id: model,
          scope,
          temperature: usePreferences.getState().temperature,
          mode: usePreferences.getState().mode,
        },
        abort.signal,
      )) {
        if (abort.signal.aborted) break;
        if (event.type === "status") setStatus(event.message);
        if (event.type === "meta") {
          setStage({ step: "found", found: event.sources.length });
          answer = {
            ...answer,
            sources: event.sources,
            search_query: event.search_query,
            model_id: event.model_id,
            prompt_version: event.prompt_version,
          };
        }
        if (event.type === "token") {
          answer = { ...answer, content: answer.content + event.text };
          setStatus("Yazıyor…");
          setStage((s) =>
            s?.step === "writing"
              ? s
              : { step: "writing", found: s?.found ?? 0 },
          );
        }
        if (event.type === "done")
          answer = {
            ...answer,
            id: event.message_id,
            status: event.status,
            metrics: event.metrics,
          };
        if (event.type === "error") {
          answer = { ...answer, status: "error" };
          setError(event.message);
        }
        setPending([base, answer]);
      }
    } catch (e) {
      if (!abort.signal.aborted) {
        failed = true;
        setError(e instanceof Error ? e.message : "Cevap alınamadı.");
        return false;
      }
    } finally {
      setBusy(false);
      setStatus("");
      setStage(null);
      // Sunucunun bağlantı kesilmesini kaydetmesine süre tanınır.
      if (abort.signal.aborted)
        await new Promise((resolve) => setTimeout(resolve, 350));
      await client.invalidateQueries({ queryKey: ["conversation", id] });
      await client.invalidateQueries({ queryKey: ["conversations"] });
      if (!failed) setPending([]);
      controller.current = null;
    }
  }
  function stop() {
    controller.current?.abort();
    setBusy(false);
    setStatus("Durduruldu");
  }
  return { send, stop, pending, busy, status, stage, error };
}
