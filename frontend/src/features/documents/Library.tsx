import { strings } from "@/lib/strings";
import { useRef, useEffect, useState } from "react";
import { useQueryClient, useMutation } from "@tanstack/react-query";
import { useNavigate } from "react-router-dom";
import {
  Ellipsis,
  FilePlus2,
  FileSearch,
  MessageSquarePlus,
  Trash2,
} from "lucide-react";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogTitle,
  DialogClose,
  Menu,
  MenuContent,
  MenuItem,
  MenuSeparator,
  MenuTrigger,
} from "@/components/ui/Menu";
import { useDeleteDocument } from "./useDeleteDocument";
import { notifyError } from "@/lib/notifyError";
import {
  useJobs,
  useList,
  type DocumentInfo,
  type Job,
} from "@/components/layout/sidebarData";
import { request } from "@/lib/api";
import { ACCEPT, kindInfo, sizeText } from "@/lib/formats";
import { useChatDraft } from "@/features/chat/draft";

/**
 * Kenar kütüphanesi (F12.3): seçim değil gezinme listesidir. Satıra tıklamak dokümanı açar;
 * sohbet kapsamı yalnız yazı kutusunun üstündeki çiplerden yönetilir. Satır menüsündeki
 * "Bu dokümanla sohbet et" yeni bir sohbeti yalnız o dokümanla başlatır.
 */
export function Library() {
  const input = useRef<HTMLInputElement>(null);
  const docs = useList<DocumentInfo>("documents");
  const jobs = useJobs();
  const client = useQueryClient();
  const navigate = useNavigate();
  const setDraftScope = useChatDraft((s) => s.setScope);
  const [target, setTarget] = useState<DocumentInfo | null>(null);
  const removal = useDeleteDocument();
  const finished = jobs.data
    ?.filter((j) => j.status === "done")
    .map((j) => j.id)
    .join(",");
  useEffect(() => {
    if (finished) void client.invalidateQueries({ queryKey: ["documents"] });
  }, [finished, client]);
  const upload = useMutation({
    mutationFn: (files: File[]) => {
      const body = new FormData();
      files.forEach((f) => body.append("files", f));
      return request<Job[]>("/documents", { method: "POST", body });
    },
    onSuccess: () => client.invalidateQueries({ queryKey: ["jobs"] }),
    onError: notifyError,
  });
  // Süren ve bu oturumda başarısız olan yüklemeler listenin başında, eskiden kalanlar sonunda.
  const visible = (jobs.data ?? []).filter((j) =>
    ["queued", "running", "failed"].includes(j.status),
  );
  const seen = useRef<Set<string> | null>(null);
  if (!seen.current && jobs.data)
    seen.current = new Set(
      jobs.data.filter((j) => j.status === "failed").map((j) => j.id),
    );
  const oldFailures = seen.current ?? new Set<string>();
  return (
    <section className="side-section" aria-label={strings.library}>
      {/* Başlık ve "Dosya ekle" kaymaz (F15.3): kaç doküman olursa olsun elinin altındadır. */}
      <div className="side-section__head">
        <h2 className="glass-pill">{strings.library}</h2>
        <input
          ref={input}
          hidden
          type="file"
          accept={ACCEPT}
          multiple
          onChange={(e) => {
            const files = Array.from(e.target.files ?? []);
            if (files.length) upload.mutate(files);
            e.target.value = "";
          }}
        />
        <button
          className="glass-btn glass-btn--sm glass-btn--ghost"
          disabled={upload.isPending}
          onClick={() => input.current?.click()}
        >
          <FilePlus2 size={16} /> {strings.uploadPdf}
        </button>
      </div>
      <div className="side-section__list">
        {/* Süren yüklemeler listenin başında: uzun kütüphanede de görünür. */}
        {jobs.error && <p role="alert">{jobs.error.message}</p>}
        {jobRows(visible.filter((j) => !oldFailures.has(j.id)))}
        {docs.isPending && <p>{strings.loadingDocs}</p>}
        {docs.error && <p role="alert">{docs.error.message}</p>}
        {docs.data?.length === 0 && <p className="quiet">{strings.noPdfs}</p>}
        {docs.data?.map((d) => (
          <div key={d.id} className="doc-row">
            <button
              type="button"
              className="doc-pick"
              onClick={() => navigate("/documents/" + d.id)}
              title={strings.openDocument}
            >
              <span>
                <strong title={d.filename}>{d.filename}</strong>
                <small>
                  {kindInfo(d.kind).label} · {sizeText(d)} ·{" "}
                  {d.stale
                    ? strings.stale
                    : d.status === "ready"
                      ? strings.ready
                      : d.status === "processing"
                        ? strings.processing
                        : strings.notReady}
                </small>
              </span>
            </button>
            {/* Satır işlemleri: sohbet satırındaki ⋯ menüsünün aynısı (asChild yok, bkz.
              ConversationList). Silmek için Dokümanlar sayfasına gitmek gerekmez. */}
            <Menu>
              <MenuTrigger
                className="row-menu"
                aria-label={d.filename + " işlemleri"}
              >
                <Ellipsis aria-hidden />
              </MenuTrigger>
              <MenuContent align="end">
                <MenuItem
                  onSelect={() => {
                    setDraftScope([d.id]);
                    navigate("/chat");
                  }}
                >
                  <MessageSquarePlus aria-hidden /> {strings.chatWithDocument}
                </MenuItem>
                <MenuItem onSelect={() => navigate("/documents/" + d.id)}>
                  <FileSearch aria-hidden /> {strings.openDocument}
                </MenuItem>
                <MenuSeparator />
                <MenuItem destructive onSelect={() => setTarget(d)}>
                  <Trash2 aria-hidden /> {strings.removeDocument}
                </MenuItem>
              </MenuContent>
            </Menu>
          </div>
        ))}
        {jobRows(visible.filter((j) => oldFailures.has(j.id)))}
      </div>
      <Dialog
        open={!!target}
        onOpenChange={(open) => {
          if (!open) setTarget(null);
        }}
      >
        <DialogContent>
          <DialogTitle>{strings.confirmDocumentDelete}</DialogTitle>
          <DialogDescription>
            {target?.filename} kütüphaneden ve sohbet kapsamlarından
            kaldırılacak.
          </DialogDescription>
          <div className="actions">
            <DialogClose type="button">{strings.cancel}</DialogClose>
            <DialogClose
              type="button"
              variant="destructive"
              disabled={removal.isPending}
              onClick={() => {
                if (target)
                  removal.mutate(target.id, {
                    onSuccess: () => setTarget(null),
                    onError: notifyError,
                  });
              }}
            >
              {strings.remove}
            </DialogClose>
          </div>
        </DialogContent>
      </Dialog>
    </section>
  );
}

function jobRows(jobs: Job[]) {
  return jobs.map((j) => (
    <div key={j.id} className="job-row">
      {j.status !== "failed" && (
        <svg
          viewBox="0 0 24 24"
          width="24"
          role="progressbar"
          aria-label={j.filename}
          aria-valuenow={Math.round(j.progress * 100)}
          aria-valuemin={0}
          aria-valuemax={100}
        >
          <circle
            cx="12"
            cy="12"
            r="9"
            fill="none"
            stroke="currentColor"
            strokeWidth="3"
            pathLength="100"
            strokeDasharray={j.progress * 100 + " 100"}
          />
        </svg>
      )}
      <span>
        {j.filename} · {j.message}
      </span>
    </div>
  ));
}
