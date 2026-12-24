import {
  Children,
  isValidElement,
  cloneElement,
  createContext,
  useContext,
  useMemo,
  useState,
  type ReactNode,
  type ReactElement,
} from "react";
import Markdown from "react-markdown";
import { unwrapAnswer } from "@/lib/answerText";
import { LOGO_ICON } from "@/lib/brand";
import { strings } from "@/lib/strings";
import remarkGfm from "remark-gfm";
import type { ChatMessage, Source } from "./types";
import { Evidence } from "./Evidence";
import {
  viewerLinkHandler,
  type ViewerSource,
} from "@/features/sources/viewerStore";
import { Lightbulb, UserRound } from "lucide-react";
import { useSmoothText } from "./useSmoothText";

// Doküman analizinde atıf sayfa numarasıdır: "(s. 12)", "(s. 3, 5)", "(s. 4–6)" (F10.6).
const PAGE_CITATION = /^\(s\. ?(\d+)(?:\s*[,–-]\s*\d+)*\)$/;

interface Glow {
  active: number | null;
  set: (n: number | null) => void;
}
/* Parlama durumu context ile iner: Markdown bileşenleri sabit kalır (useMemo), durum
 * değişince yalnız atıf bağlantıları yeniden çizilir; bağlantı yeniden kurulmadığı için
 * klavye odağı kaybolmaz. */
const GlowContext = createContext<Glow | null>(null);

function CitationLink({
  part,
  source,
  sources,
}: {
  part: string;
  source: Source;
  sources: Source[];
}) {
  const glow = useContext(GlowContext);
  return (
    <a
      className="citation"
      href={
        "/api/documents/" +
        encodeURIComponent(source.document_id) +
        "/file#page=" +
        source.page
      }
      target="_blank"
      rel="noreferrer"
      onClick={viewerLinkHandler(sources, sources.indexOf(source))}
      onMouseEnter={() => glow?.set(source.n)}
      onMouseLeave={() => glow?.set(null)}
      onFocus={() => glow?.set(source.n)}
      onBlur={() => glow?.set(null)}
      data-active={glow?.active === source.n || undefined}
      aria-label={source.filename + ", sayfa " + source.page}
    >
      {part}
      <span role="tooltip">
        {source.filename} · s. {source.page}
        <br />
        {source.text}
      </span>
    </a>
  );
}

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
            const pageSource: ViewerSource = { ...pageDoc, page, text: "" };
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
                onClick={viewerLinkHandler([pageSource], 0)}
                aria-label={pageDoc.filename + ", sayfa " + page}
              >
                {part}
              </a>
            );
          }
          const match = /^\[(\d+)\]$/.exec(part);
          const source = match && sources.find((s) => s.n === Number(match[1]));
          return source ? (
            <CitationLink
              key={i}
              part={part}
              source={source}
              sources={sources}
            />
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

/** Modelin cevaptan önce çıkardığı hükümler ve değerlendirme (F14.3); yoksa boş metin. */
function basisText(message: ChatMessage): string {
  const basis = message.metrics.basis as
    { rule?: string; reasoning?: string } | undefined;
  return [
    basis?.rule && "**İlgili hüküm**\n\n" + basis.rule,
    basis?.reasoning && "**Değerlendirme**\n\n" + basis.reasoning,
  ]
    .filter(Boolean)
    .join("\n\n");
}

/** Yorumlu modda (F10.5) cevabın sonundaki "**Değerlendirme:**" paragrafı: modelin yorumudur,
 * kaynaklı cevaptan ayrı kartta gösterilir (F15.4). */
const COMMENTARY = /(?:^|\n)\s*\*\*Değerlendirme:?\*\*:?\s*/;

export function splitCommentary(content: string, promptVersion: string) {
  const match = promptVersion?.startsWith("rag_analysis")
    ? COMMENTARY.exec(content)
    : null;
  if (!match) return { answer: content, commentary: "" };
  return {
    answer: content.slice(0, match.index).trimEnd(),
    commentary: content.slice(match.index + match[0].length),
  };
}

export function MessageView({
  message,
  streaming = false,
  modelName,
  children,
}: {
  message: ChatMessage;
  /** Bu cevap şu an akıyor mu: metin yumuşak açılır, sonunda imleç yanıp söner. */
  streaming?: boolean;
  /** Cevabın altında gösterilecek model adı (yoksa kimliği). */
  modelName?: string;
  /** Cevabın altındaki eylemler (Kopyala, Yeniden üret). */
  children?: ReactNode;
}) {
  // Metindeki [n] ile n. kaynak kartı karşılıklı parlar (F12.2).
  const [active, setActive] = useState<number | null>(null);
  const glow = useMemo<Glow>(() => ({ active, set: setActive }), [active]);
  // Model cevabı bir kod çitine sarmışsa (```markdown) düz yazı olarak çizilsin.
  const content = unwrapAnswer(useSmoothText(message.content, streaming));
  const { answer, commentary } = splitCommentary(
    content,
    message.prompt_version,
  );
  const basis = basisText(message);
  // Tek dokümanın analizinde "(s. N)" o dokümanın sayfasına bağlanır.
  const pageDoc =
    message.prompt_version?.startsWith("doc_report") &&
    message.sources.length === 1
      ? message.sources[0]
      : undefined;
  const components = useMemo(() => {
    const cite = (children: ReactNode) =>
      citations(children, message.sources, pageDoc);
    return {
      p: ({ children }: { children?: ReactNode }) => <p>{cite(children)}</p>,
      li: ({ children }: { children?: ReactNode }) => <li>{cite(children)}</li>,
      td: ({ children }: { children?: ReactNode }) => <td>{cite(children)}</td>,
      a: ({ children, href }: { children?: ReactNode; href?: string }) => (
        <a href={href} target="_blank" rel="noreferrer">
          {children}
        </a>
      ),
      img: ({ alt }: { alt?: string }) => <span>{alt}</span>,
    };
  }, [message.sources, pageDoc]);
  const markdown = (text: string) => (
    <Markdown remarkPlugins={[remarkGfm]} skipHtml components={components}>
      {text}
    </Markdown>
  );
  return (
    <GlowContext.Provider value={glow}>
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
              <img src={LOGO_ICON} alt={strings.brand} />
            )}
          </span>
          {message.role === "user" ? "Sen" : strings.brand}
        </header>
        {streaming && !message.content && (
          <span className="typing" role="status" aria-label="PÖL yazıyor">
            <i />
            <i />
            <i />
          </span>
        )}
        {message.status === "not_found" && (
          <p className="answer-notice">
            Bu bilgi seçili dokümanlarda bulunamadı. Kapsamı genişlet ya da
            soruyu farklı sor.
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
        <div className="markdown answer-text">{markdown(answer)}</div>
        {commentary && (
          <aside className="commentary markdown" aria-label="Değerlendirme">
            <h3>
              <Lightbulb size={14} aria-hidden /> Değerlendirme
              <small>modelin yorumu</small>
            </h3>
            {markdown(commentary)}
          </aside>
        )}
        {message.role === "assistant" && (
          <Evidence
            message={message}
            basis={basis && markdown(basis)}
            modelName={modelName}
            streaming={streaming}
            active={active}
            onActive={setActive}
            actions={children}
          />
        )}
      </article>
    </GlowContext.Provider>
  );
}
