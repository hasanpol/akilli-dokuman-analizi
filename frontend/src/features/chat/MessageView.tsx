import {
  Children,
  isValidElement,
  cloneElement,
  type ReactNode,
  type ReactElement,
} from "react";
import Markdown from "react-markdown";
import { unwrapAnswer } from "@/lib/answerText";
import remarkGfm from "remark-gfm";
import type { ChatMessage, Source } from "./types";
import { SourcesPanel } from "./SourcesPanel";
import { pdfLinkHandler } from "@/lib/pdf";
import { notifyError } from "@/lib/notifyError";
import { Sparkles, UserRound } from "lucide-react";
import { useSmoothText } from "./useSmoothText";

// Doküman analizinde atıf sayfa numarasıdır: "(s. 12)", "(s. 3, 5)", "(s. 4–6)" (F10.6).
const PAGE_CITATION = /^\(s\. ?(\d+)(?:\s*[,–-]\s*\d+)*\)$/;

function citations(
  children: ReactNode,
  sources: Source[],
  pageDoc?: Source,
): ReactNode {
  return Children.map(children, (child) => {
    if (typeof child === "string")
      return child
        .split(/(\[\d+\]|\(s\. ?\d+(?:\s*[,–-]\s*\d+)*\))/g)
        .map((part, i) => {
          const pageMatch = pageDoc && PAGE_CITATION.exec(part);
          if (pageDoc && pageMatch) {
            const page = Number(pageMatch[1]);
            return (
              <a
                key={i}
                className="citation"
                href={
                  "/api/documents/" +
                  encodeURIComponent(pageDoc.document_id) +
                  "/file#page=" +
                  page
                }
                target="_blank"
                rel="noreferrer"
                onClick={pdfLinkHandler(pageDoc.document_id, page, notifyError)}
                aria-label={pageDoc.filename + ", sayfa " + page}
              >
                {part}
              </a>
            );
          }
          const match = /^\[(\d+)\]$/.exec(part);
          const source = match && sources.find((s) => s.n === Number(match[1]));
          return source ? (
            <a
              key={i}
              className="citation"
              href={
                "/api/documents/" +
                encodeURIComponent(source.document_id) +
                "/file#page=" +
                source.page
              }
              target="_blank"
              rel="noreferrer"
              onClick={pdfLinkHandler(
                source.document_id,
                source.page,
                notifyError,
              )}
              aria-label={source.filename + ", sayfa " + source.page}
            >
              {part}
              <span role="tooltip">
                {source.filename} · s. {source.page}
                <br />
                {source.text}
              </span>
            </a>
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
        citations(element.props.children, sources, pageDoc),
      );
    }
    return child;
  });
}
export function MessageView({
  message,
  streaming = false,
  children,
}: {
  message: ChatMessage;
  /** Bu cevap şu an akıyor mu: metin yumuşak açılır, sonunda imleç yanıp söner. */
  streaming?: boolean;
  children?: ReactNode;
}) {
  // Model cevabı bir kod çitine sarmışsa (```markdown) düz yazı olarak çizilsin.
  const content = unwrapAnswer(useSmoothText(message.content, streaming));
  // Tek dokümanın analizinde "(s. N)" o dokümanın sayfasına bağlanır.
  const pageDoc =
    message.prompt_version?.startsWith("doc_report") &&
    message.sources.length === 1
      ? message.sources[0]
      : undefined;
  const cite = (children: ReactNode) =>
    citations(children, message.sources, pageDoc);
  return (
    <article
      className={"message glass-panel message-" + message.role}
      data-status={message.status}
      data-streaming={streaming || undefined}
      data-fresh={message.id < 0 || undefined}
      aria-live={
        message.role === "assistant" && message.id < 0 ? "polite" : undefined
      }
      aria-atomic="false"
    >
      <header>
        <span className="message-avatar" aria-hidden>
          {message.role === "user" ? (
            <UserRound size={13} />
          ) : (
            <Sparkles size={13} />
          )}
        </span>
        {message.role === "user" ? "Sen" : "Asistan"}
      </header>
      {streaming && !message.content && (
        <span className="typing" role="status" aria-label="Asistan yazıyor">
          <i />
          <i />
          <i />
        </span>
      )}
      {message.status === "not_found" && (
        <p className="answer-notice">
          Bu bilgi seçili dokümanlarda bulunamadı. Kapsamı genişlet ya da soruyu
          farklı sor.
        </p>
      )}
      {message.status === "stopped" && (
        <p className="answer-notice">Üretim durduruldu.</p>
      )}
      {message.status === "error" && (
        <p className="answer-notice">
          Cevap tamamlanamadı. Yeniden deneyebilirsin.
        </p>
      )}
      <div className="markdown">
        <Markdown
          remarkPlugins={[remarkGfm]}
          skipHtml
          components={{
            p: ({ children }) => <p>{cite(children)}</p>,
            li: ({ children }) => <li>{cite(children)}</li>,
            td: ({ children }) => <td>{cite(children)}</td>,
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
      <SourcesPanel message={message} />
      {children}
    </article>
  );
}
