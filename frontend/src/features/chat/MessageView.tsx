import {
  Children,
  isValidElement,
  cloneElement,
  type ReactNode,
  type ReactElement,
} from "react";
import Markdown from "react-markdown";
import remarkGfm from "remark-gfm";
import type { ChatMessage, Source } from "./types";
import { SourcesPanel } from "./SourcesPanel";
import { pdfLinkHandler } from "@/lib/pdf";
import { notifyError } from "@/lib/notifyError";

function citations(children: ReactNode, sources: Source[]): ReactNode {
  return Children.map(children, (child) => {
    if (typeof child === "string")
      return child.split(/(\[\d+\])/g).map((part, i) => {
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
        citations(element.props.children, sources),
      );
    }
    return child;
  });
}
export function MessageView({
  message,
  children,
}: {
  message: ChatMessage;
  children?: ReactNode;
}) {
  return (
    <article
      className={"message message-" + message.role}
      data-status={message.status}
      aria-live={
        message.role === "assistant" && message.id < 0 ? "polite" : undefined
      }
      aria-atomic="false"
    >
      <header>{message.role === "user" ? "Sen" : "Asistan"}</header>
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
            p: ({ children }) => <p>{citations(children, message.sources)}</p>,
            li: ({ children }) => (
              <li>{citations(children, message.sources)}</li>
            ),
            td: ({ children }) => (
              <td>{citations(children, message.sources)}</td>
            ),
            a: ({ children, href }) => (
              <a href={href} target="_blank" rel="noreferrer">
                {children}
              </a>
            ),
            img: ({ alt }) => <span>{alt}</span>,
          }}
        >
          {message.content}
        </Markdown>
      </div>
      <SourcesPanel message={message} />
      {children}
    </article>
  );
}
