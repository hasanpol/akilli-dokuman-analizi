import {
  Children,
  cloneElement,
  isValidElement,
  useEffect,
  useRef,
  useState,
  type ReactElement,
  type ReactNode,
} from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import Markdown from "react-markdown";
import { unwrapAnswer } from "@/lib/answerText";
import remarkGfm from "remark-gfm";
import { RefreshCw, Sparkles, Square } from "lucide-react";
import { request } from "@/lib/api";
import { streamAnalysis } from "@/lib/sse";
import { usePreferences } from "@/app/preferences";
import type { components } from "@/types/api.gen";

type Analysis = components["schemas"]["AnalysisOut"];
const PAGE = /(\(s\. ?\d+(?:\s*[,–-]\s*\d+)*\))/g;

/** "(s. 12)" atıflarını sayfaya götüren düğmelere çevirir (kalın/italik içinde de). */
function pageLinks(
  children: ReactNode,
  onPage: (page: number) => void,
): ReactNode {
  return Children.map(children, (child) => {
    if (typeof child === "string")
      return child.split(PAGE).map((part, i) => {
        const match = /^\(s\. ?(\d+)/.exec(part);
        return match && i % 2 ? (
          <button
            key={i}
            type="button"
            className="citation page-citation"
            onClick={() => onPage(Number(match[1]))}
            aria-label={"Sayfa " + match[1] + " önizlemesini aç"}
          >
            {part}
          </button>
        ) : (
          part
        );
      });
    if (
      isValidElement(child) &&
      !["a", "code", "pre"].includes(String(child.type))
    ) {
      const element = child as ReactElement<{ children?: ReactNode }>;
      return cloneElement(
        element,
        {},
        pageLinks(element.props.children, onPage),
      );
    }
    return child;
  });
}

function seconds(ms: unknown) {
  return typeof ms === "number"
    ? (ms / 1000).toLocaleString("tr-TR", { maximumFractionDigits: 1 }) + " sn"
    : "";
}

/**
 * Doküman analizi (F10.6): dokümanın tamamı bölüm bölüm okunur, notlar birleştirilir ve
 * özet / ana konular / önemli bilgiler / değerlendirme raporu yazılır. Rapor saklanır;
 * aynı doküman için ikinci açılış anında gelir.
 */
export function AnalysisPanel({
  documentId,
  onPage,
}: {
  documentId: string;
  onPage: (page: number) => void;
}) {
  const client = useQueryClient();
  const model = usePreferences((s) => s.model);
  const key = ["analysis", documentId];
  const saved = useQuery({
    queryKey: key,
    queryFn: ({ signal }) =>
      request<Analysis | null>(
        "/documents/" + encodeURIComponent(documentId) + "/analysis",
        { signal },
      ),
  });
  const [running, setRunning] = useState(false);
  const [status, setStatus] = useState({ message: "", ratio: 0 });
  const [text, setText] = useState("");
  const [error, setError] = useState("");
  const abort = useRef<AbortController | null>(null);
  useEffect(() => () => abort.current?.abort(), []);

  async function run(force: boolean) {
    abort.current?.abort();
    const controller = new AbortController();
    abort.current = controller;
    setRunning(true);
    setError("");
    setText("");
    setStatus({ message: "Başlatılıyor…", ratio: 0 });
    try {
      for await (const event of streamAnalysis(
        documentId,
        { model_id: model, force },
        controller.signal,
      )) {
        if (event.type === "status")
          setStatus({ message: event.message, ratio: event.ratio });
        if (event.type === "token") setText((t) => t + event.text);
        if (event.type === "done") client.setQueryData(key, event.analysis);
        if (event.type === "error") setError(event.message);
      }
    } catch (e) {
      if (!controller.signal.aborted) setError((e as Error).message);
    } finally {
      if (abort.current === controller) {
        setRunning(false);
        setText("");
      }
    }
  }
  function stop() {
    abort.current?.abort();
    setRunning(false);
    setText("");
  }

  const analysis = saved.data;
  const content = unwrapAnswer(running ? text : (analysis?.content ?? ""));
  const metrics = analysis?.metrics ?? {};
  const wrap = (children: ReactNode) => pageLinks(children, onPage);
  return (
    <section className="analysis-panel glass-panel" aria-busy={running}>
      <header className="analysis-head">
        <div>
          <h2>
            <Sparkles size={16} aria-hidden /> Doküman analizi
          </h2>
          {analysis && !running && (
            <p className="muted">
              {analysis.model_id} ·{" "}
              {new Date(analysis.created_at).toLocaleString("tr-TR")}
              {metrics.duration_ms !== undefined &&
                " · " + seconds(metrics.duration_ms)}
            </p>
          )}
        </div>
        {running ? (
          <button
            type="button"
            className="glass-btn glass-btn--sm glass-btn--danger"
            onClick={stop}
          >
            <Square size={13} aria-hidden /> Durdur
          </button>
        ) : (
          <button
            type="button"
            className="glass-btn glass-btn--sm glass-btn--primary"
            disabled={saved.isPending}
            onClick={() => void run(!!analysis)}
          >
            {analysis ? (
              <>
                <RefreshCw size={14} aria-hidden /> Yeniden oluştur
              </>
            ) : (
              <>
                <Sparkles size={14} aria-hidden /> Analizi oluştur
              </>
            )}
          </button>
        )}
      </header>
      {!analysis && !running && !saved.isPending && (
        <p className="muted">
          Dokümanın tamamı okunur; özet, ana konular, önemli bilgiler (tarih,
          sayı, yükümlülük) ve değerlendirme sayfa atıflarıyla yazılır. Uzun
          dokümanda birkaç dakika sürebilir; sonuç saklanır.
        </p>
      )}
      {running && (
        <div role="status" className="analysis-status">
          <span>{status.message}</span>
          <progress
            className="glass-progress"
            aria-label="Analiz ilerlemesi"
            value={status.ratio}
            max={1}
          />
        </div>
      )}
      {(error || saved.error) && (
        <p role="alert">{error || saved.error?.message}</p>
      )}
      {content && (
        <div className="markdown">
          <Markdown
            remarkPlugins={[remarkGfm]}
            skipHtml
            components={{
              p: ({ children }) => <p>{wrap(children)}</p>,
              li: ({ children }) => <li>{wrap(children)}</li>,
              td: ({ children }) => <td>{wrap(children)}</td>,
              a: ({ children, href }) => (
                <a href={href} target="_blank" rel="noreferrer">
                  {children}
                </a>
              ),
              img: ({ alt }) => <span>{alt}</span>,
            }}
          >
            {content}
          </Markdown>
        </div>
      )}
      {analysis && !running && (
        <p className="muted analysis-note">
          Değerlendirme bölümü modelin yorumudur; karar vermeden önce atıf
          verilen sayfaları kontrol edin.
        </p>
      )}
    </section>
  );
}
