import { useEffect, useRef, useState } from "react";
import { FileText, Trash2, UploadCloud } from "lucide-react";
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
  const [drag, setDrag] = useState(false);
  const picker = useRef<HTMLInputElement>(null);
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
      <header className="page-head">
        <h1>Dokümanlar</h1>
        {!!docs.data?.length && <p>{docs.data.length} PDF kütüphanede</p>}
      </header>
      <div
        className="upload-area glass-panel"
        data-drag={drag}
        onDragOver={(e) => {
          e.preventDefault();
          setDrag(true);
        }}
        onDragLeave={() => setDrag(false)}
        onDrop={(e) => {
          e.preventDefault();
          setDrag(false);
          if (!busy) void upload(Array.from(e.dataTransfer.files));
        }}
      >
        <div className="upload-copy">
          <span className="upload-icon" aria-hidden>
            <UploadCloud size={22} />
          </span>
          <span>
            <strong>PDF dosyalarını buraya bırak veya seç</strong>
            <span className="muted">
              Birden çok dosya seçebilirsin; işlem arka planda sürer.
            </span>
          </span>
        </div>
        <input
          ref={picker}
          hidden
          type="file"
          multiple
          accept=".pdf,application/pdf"
          aria-label="PDF dosyalarını seç"
          disabled={busy}
          onChange={(e) => {
            void upload(Array.from(e.target.files ?? []));
            e.target.value = "";
          }}
        />
        <button
          type="button"
          className="glass-btn glass-btn--primary"
          disabled={busy}
          onClick={() => picker.current?.click()}
        >
          PDF seç
        </button>
      </div>
      {error && <p role="alert">{error}</p>}
      {error && files.length > 0 && (
        <button
          className="glass-btn glass-btn--sm"
          disabled={busy}
          onClick={() => void upload(files)}
        >
          Yüklemeyi tekrar dene
        </button>
      )}
      {jobs.data?.map((j) => (
        <div className="job-progress glass-panel" key={j.id}>
          <strong>{j.filename}</strong>
          <p className="muted">{j.message}</p>
          <progress
            className="glass-progress"
            aria-label={j.filename}
            value={j.progress}
            max={1}
          />
          {j.status === "failed" &&
            (retryFiles[j.filename] ? (
              <button
                className="glass-btn glass-btn--sm"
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
        <article
          className="document-row glass-panel glass-panel--hover"
          key={d.id}
        >
          <div className="document-info">
            <Link to={"/documents/" + d.id}>
              <FileText size={18} aria-hidden />
              {d.filename}
            </Link>
            <p className="muted">
              {d.page_count} sayfa · {d.chunk_count} parça ·{" "}
              {d.stale ? "İndeks güncellemesi gerekli" : "Hazır"}
            </p>
          </div>
          <button
            className="glass-btn glass-btn--sm glass-btn--danger"
            aria-label={d.filename + " dokümanını sil"}
            onClick={() => setTarget(d)}
          >
            <Trash2 size={15} aria-hidden /> Sil
          </button>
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
          <div className="actions">
            <DialogClose>Vazgeç</DialogClose>
            <button
              className="glass-btn glass-btn--sm glass-btn--danger"
              disabled={busy}
              onClick={() => void remove()}
            >
              Sil
            </button>
          </div>
        </DialogContent>
      </Dialog>
    </section>
  );
}
