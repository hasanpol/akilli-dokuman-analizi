import { useRef, useState } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { Surface } from "@/components/ui/Glass";
import { Select } from "@/components/ui/Controls";
import {
  useList,
  useModels,
  states,
  type DocumentInfo,
  type Job,
} from "@/components/layout/sidebarData";
import { request } from "@/lib/api";
import { notifyError } from "@/lib/notifyError";

export function Composer({
  busy,
  send,
  stop,
  scope,
  model,
  onScope,
  onModel,
}: {
  busy: boolean;
  send: (text: string) => Promise<void | boolean>;
  stop: () => void;
  scope: string[];
  model: string;
  onScope: (ids: string[]) => void;
  onModel: (id: string) => void;
}) {
  const [text, setText] = useState("");
  const [uploading, setUploading] = useState(false);
  const input = useRef<HTMLInputElement>(null);
  const submitting = useRef(false);
  const client = useQueryClient();
  const documents = useList<DocumentInfo>("documents");
  const models = useModels();
  const jobs = useList<Job>("jobs", 3000);
  async function upload(files: File[]) {
    if (!files.length) return;
    setUploading(true);
    try {
      const body = new FormData();
      files.forEach((f) => body.append("files", f));
      await request("/documents", { method: "POST", body });
      await client.invalidateQueries({ queryKey: ["jobs"] });
    } catch (e) {
      notifyError(e as Error);
    } finally {
      setUploading(false);
    }
  }
  async function submit() {
    if (!text.trim() || busy || submitting.current) return;
    const content = text.trim();
    submitting.current = true;
    try {
      if (await send(content) === false) return;
      setText((current) => (current.trim() === content ? "" : current));
    } catch (error) {
      notifyError(error as Error);
    } finally {
      submitting.current = false;
    }
  }
  return (
    <Surface
      className="composer rounded-[24px]"
      onDragOver={(e) => e.preventDefault()}
      onDrop={(e) => {
        e.preventDefault();
        void upload(Array.from(e.dataTransfer.files));
      }}
    >
      <form
        onSubmit={(e) => {
          e.preventDefault();
          void submit();
        }}
      >
        <textarea
          aria-label="Sorunu yaz"
          placeholder="Dokümanların hakkında sor…"
          maxLength={4000}
          value={text}
          onChange={(e) => setText(e.target.value)}
          onKeyDown={(e) => {
            if (
              e.key === "Enter" &&
              !e.shiftKey &&
              !e.nativeEvent.isComposing
            ) {
              e.preventDefault();
              void submit();
            }
          }}
        />
        <div className="composer-tools">
          <input
            hidden
            ref={input}
            type="file"
            accept=".pdf,application/pdf"
            multiple
            onChange={(e) => {
              void upload(Array.from(e.target.files ?? []));
              e.target.value = "";
            }}
          />
          <button
            type="button"
            disabled={uploading}
            onClick={() => input.current?.click()}
          >
            ＋ PDF
          </button>
          <details>
            <summary>
              {scope.length ? scope.length + " doküman içinde" : "Genel sohbet"}
            </summary>
            <div className="scope-options">
              {documents.data?.map((d) => (
                <label key={d.id}>
                  <input
                    type="checkbox"
                    disabled={busy}
                    checked={scope.includes(d.id)}
                    onChange={(e) =>
                      onScope(
                        e.target.checked
                          ? [...scope, d.id]
                          : scope.filter((id) => id !== d.id),
                      )
                    }
                  />
                  {d.filename}
                </label>
              ))}
            </div>
          </details>
          <Select
            label="Model"
            value={model}
            disabled={busy}
            options={(models.data ?? []).map((m) => ({
              value: m.id,
              label: m.label + " · " + states[m.state],
            }))}
            onValueChange={(id) => {
              if (id) onModel(id);
            }}
          />
          {busy ? (
            <button type="button" onClick={stop}>
              Durdur
            </button>
          ) : (
            <button disabled={!text.trim()}>Gönder</button>
          )}
        </div>
        {model === "bilge-9b" && (
          <p>
            Bilge ile geliştirilmiştir ·{" "}
            <a
              href="https://bilge.gov.tr/license"
              target="_blank"
              rel="noreferrer"
            >
              Lisans
            </a>
          </p>
        )}
        {uploading && <p role="status">PDF yükleniyor…</p>}
        {jobs.data
          ?.filter((j) => j.status === "running" || j.status === "queued")
          .map((j) => (
            <div key={j.id} role="status">
              {j.filename} · {j.message}
              <progress aria-label={j.filename} value={j.progress} max={1} />
            </div>
          ))}
      </form>
    </Surface>
  );
}
