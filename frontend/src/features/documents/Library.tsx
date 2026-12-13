import { strings } from "@/lib/strings";
import { useRef, useEffect } from "react";
import { useQueryClient, useMutation } from "@tanstack/react-query";
import { FilePlus2 } from "lucide-react";
import { notifyError } from "@/lib/notifyError";
import {
  useList,
  type DocumentInfo,
  type Job,
} from "@/components/layout/sidebarData";
import { request } from "@/lib/api";
import { ACCEPT, kindInfo, sizeText } from "@/lib/formats";

export function Library({
  scope,
  onScope,
  disabled,
}: {
  scope: string[];
  onScope: (ids: string[]) => void;
  disabled: boolean;
}) {
  const input = useRef<HTMLInputElement>(null);
  const docs = useList<DocumentInfo>("documents");
  const jobs = useList<Job>("jobs", 3000);
  const client = useQueryClient();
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
  return (
    <section>
      <h2 className="glass-pill">{strings.library}</h2>
      {docs.isPending && <p>{strings.loadingDocs}</p>}
      {docs.error && <p role="alert">{docs.error.message}</p>}
      {docs.data?.length === 0 && <p className="quiet">{strings.noPdfs}</p>}
      {docs.data?.map((d) => (
        <label key={d.id} className="doc-row">
          <input
            type="checkbox"
            disabled={disabled}
            checked={scope.includes(d.id)}
            onChange={(e) =>
              onScope(
                e.target.checked
                  ? [...scope, d.id]
                  : scope.filter((id) => id !== d.id),
              )
            }
          />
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
        </label>
      ))}
      {jobs.error && <p role="alert">{jobs.error.message}</p>}
      {jobs.data
        ?.filter((j) => ["queued", "running", "failed"].includes(j.status))
        .map((j) => (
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
        ))}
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
        className="text-action glass-btn glass-btn--sm glass-btn--ghost"
        disabled={upload.isPending}
        onClick={() => input.current?.click()}
      >
        <FilePlus2 size={16} /> {strings.uploadPdf}
      </button>
    </section>
  );
}
