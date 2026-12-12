import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { useQueryClient } from "@tanstack/react-query";
import {
  useList,
  type DocumentInfo,
  type Job,
} from "@/components/layout/sidebarData";
import { request } from "@/lib/api";
import {
  Dialog,
  DialogContent,
  DialogTitle,
  DialogClose,
} from "@/components/ui/Menu";

export function DocumentsPage() {
  const docs = useList<DocumentInfo>("documents"),
    jobs = useList<Job>("jobs", 1000);
  const client = useQueryClient();
  const [target, setTarget] = useState<DocumentInfo | null>(null);
  const [busy, setBusy] = useState(false),
    [error, setError] = useState("");
  const [files, setFiles] = useState<File[]>([]);
  const [retryFiles, setRetryFiles] = useState<Record<string, File>>({});
  const completed = jobs.data
    ?.filter((j) => j.status === "done")
    .map((j) => j.id)
    .join(",");
  useEffect(() => {
    void client.invalidateQueries({ queryKey: ["documents"] });
  }, [completed, client]);
  async function upload(selected: File[]) {
    if (!selected.length) return;
    setFiles(selected);
    setRetryFiles((previous) => ({
      ...previous,
      ...Object.fromEntries(selected.map((file) => [file.name, file])),
    }));
    setBusy(true);
    setError("");
    try {
      const body = new FormData();
      selected.forEach((f) => body.append("files", f));
      await request("/documents", { method: "POST", body });
      await client.invalidateQueries({ queryKey: ["jobs"] });
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }
  async function remove() {
    if (!target) return;
    setBusy(true);
    setError("");
    try {
      await request("/documents/" + encodeURIComponent(target.id), {
        method: "DELETE",
      });
      setTarget(null);
      await client.invalidateQueries();
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }
  return (
    <section className="document-page">
      <h1>Dokümanlar</h1>
      <label
        className="upload-area"
        onDragOver={(e) => e.preventDefault()}
        onDrop={(e) => {
          e.preventDefault();
          if (!busy) void upload(Array.from(e.dataTransfer.files));
        }}
      >
        PDF dosyalarını buraya bırak veya seç
        <input
          type="file"
          multiple
          accept=".pdf,application/pdf"
          disabled={busy}
          onChange={(e) => {
            void upload(Array.from(e.target.files ?? []));
            e.target.value = "";
          }}
        />
      </label>
      {error && <p role="alert">{error}</p>}
      {error && files.length > 0 && (
        <button disabled={busy} onClick={() => void upload(files)}>
          Yüklemeyi tekrar dene
        </button>
      )}
      {jobs.data?.map((j) => (
        <div className="job-progress" key={j.id}>
          <strong>{j.filename}</strong>
          <p>{j.message}</p>
          <progress aria-label={j.filename} value={j.progress} max={1} />
          {j.status === "failed" &&
            (retryFiles[j.filename] ? (
              <button
                disabled={busy}
                onClick={() => void upload([retryFiles[j.filename]])}
              >
                Tekrar dene
              </button>
            ) : (
              <p>Tekrar denemek için dosyayı yeniden seçin.</p>
            ))}
        </div>
      ))}
      {jobs.error && <p role="alert">{jobs.error.message}</p>}
      {docs.isPending && <p role="status">Belgeler yükleniyor…</p>}
      {docs.error && <p role="alert">{docs.error.message}</p>}
      {docs.data?.length === 0 && <p>Henüz PDF yüklenmedi.</p>}
      {docs.data?.map((d) => (
        <article className="document-row" key={d.id}>
          <Link to={"/documents/" + d.id}>{d.filename}</Link>
          <p>
            {d.page_count} sayfa · {d.chunk_count} parça ·{" "}
            {d.stale ? "İndeks güncellemesi gerekli" : "Hazır"}
          </p>
          <button onClick={() => setTarget(d)}>Sil</button>
        </article>
      ))}
      <Dialog
        open={!!target}
        onOpenChange={(open) => {
          if (!open) setTarget(null);
        }}
      >
        <DialogContent>
          <DialogTitle>Doküman silinsin mi?</DialogTitle>
          <p>
            {target?.filename} kütüphaneden ve sohbet kapsamlarından
            kaldırılacak.
          </p>
          <DialogClose>Vazgeç</DialogClose>
          <button disabled={busy} onClick={() => void remove()}>
            Sil
          </button>
        </DialogContent>
      </Dialog>
    </section>
  );
}
