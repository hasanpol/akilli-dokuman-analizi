import { useEffect, useMemo, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  FileText,
  FlaskConical,
  FolderOpen,
  MessageSquare,
  MessageSquarePlus,
  type LucideIcon,
} from "lucide-react";
import { useList, type Conversation, type DocumentInfo } from "./sidebarData";
import { useChatDraft } from "@/features/chat/draft";

interface Command {
  id: string;
  label: string;
  group: string;
  icon: LucideIcon;
  run: () => void;
}

/** Türkçe büyük/küçük harf ve aksan farkı gözetmeden arama için. */
function fold(text: string): string {
  return (
    text
      .toLocaleLowerCase("tr")
      .normalize("NFD")
      .replace(/[\u0300-\u036f]/g, "")
      // "IZIN" → "ızın": noktasız ı da i sayılır, böylece "izin" ile eşleşir.
      .replace(/ı/g, "i")
  );
}

/**
 * Komut paleti (F12.7): `Ctrl+K` ile açılır. Sayfalar, son sohbetler ve dokümanlar tek
 * kutudan aranır; ↑ ↓ ile seçilir, Enter çalıştırır, Esc kapatır.
 */
export function CommandPalette() {
  const [open, setOpen] = useState(false);
  const [query, setQuery] = useState("");
  const [active, setActive] = useState(0);
  const dialog = useRef<HTMLDialogElement>(null);
  const navigate = useNavigate();
  const conversations = useList<Conversation>("conversations");
  const documents = useList<DocumentInfo>("documents");

  useEffect(() => {
    const hotkey = (e: KeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        setOpen((v) => !v);
      }
    };
    window.addEventListener("keydown", hotkey);
    return () => window.removeEventListener("keydown", hotkey);
  }, []);
  useEffect(() => {
    const element = dialog.current;
    if (!element) return;
    if (open && !element.open) {
      setQuery("");
      setActive(0);
      element.showModal?.();
      if (!element.showModal) element.setAttribute("open", "");
    } else if (!open && element.open) {
      element.close?.();
      if (!element.close) element.removeAttribute("open");
    }
  }, [open]);

  const commands = useMemo<Command[]>(() => {
    const go = (path: string) => () => navigate(path);
    const list: Command[] = [
      {
        id: "new",
        label: "Yeni sohbet",
        group: "Sayfalar",
        icon: MessageSquarePlus,
        run: () => {
          useChatDraft.getState().setScope(null);
          navigate("/chat");
        },
      },
      {
        id: "docs",
        label: "Dokümanlar",
        group: "Sayfalar",
        icon: FolderOpen,
        run: go("/documents"),
      },
      {
        id: "lab",
        label: "Laboratuvar",
        group: "Sayfalar",
        icon: FlaskConical,
        run: go("/lab"),
      },
    ];
    for (const c of (conversations.data ?? []).slice(0, 8))
      list.push({
        id: "c" + c.id,
        label: c.title || "Adsız sohbet",
        group: "Sohbetler",
        icon: MessageSquare,
        run: go("/chat/" + c.id),
      });
    for (const d of documents.data ?? [])
      list.push({
        id: "d" + d.id,
        label: d.filename,
        group: "Dokümanlar",
        icon: FileText,
        run: go("/documents/" + d.id),
      });
    return list;
  }, [conversations.data, documents.data, navigate]);

  const visible = commands.filter((c) =>
    fold(c.label).includes(fold(query.trim())),
  );
  const current = Math.min(active, Math.max(visible.length - 1, 0));
  function choose(command: Command | undefined) {
    if (!command) return;
    setOpen(false);
    command.run();
  }

  return (
    <dialog
      ref={dialog}
      className="command-palette glass-panel"
      aria-label="Komut paleti"
      onClose={() => setOpen(false)}
      onClick={(e) => {
        if (e.target === dialog.current) setOpen(false);
      }}
    >
      {open && (
        <>
          <input
            autoFocus
            className="glass-field"
            role="combobox"
            aria-expanded="true"
            aria-controls="command-list"
            aria-activedescendant={
              visible[current] ? "cmd-" + visible[current].id : undefined
            }
            placeholder="Sayfa, sohbet ya da doküman ara…"
            value={query}
            onChange={(e) => {
              setQuery(e.target.value);
              setActive(0);
            }}
            onKeyDown={(e) => {
              if (e.key === "ArrowDown") {
                e.preventDefault();
                setActive((current + 1) % Math.max(visible.length, 1));
              } else if (e.key === "ArrowUp") {
                e.preventDefault();
                setActive(
                  (current - 1 + visible.length) % Math.max(visible.length, 1),
                );
              } else if (e.key === "Enter") {
                e.preventDefault();
                choose(visible[current]);
              } else if (e.key === "Escape") {
                setOpen(false);
              }
            }}
          />
          <ul id="command-list" role="listbox" aria-label="Sonuçlar">
            {visible.map((c, i) => (
              <li
                key={c.id}
                id={"cmd-" + c.id}
                role="option"
                aria-selected={i === current}
                onMouseEnter={() => setActive(i)}
                onClick={() => choose(c)}
              >
                <c.icon size={15} aria-hidden />
                <span>{c.label}</span>
                <small>{c.group}</small>
              </li>
            ))}
            {!visible.length && <li className="muted">Sonuç yok</li>}
          </ul>
          <p className="command-hint muted">↑ ↓ seç · Enter aç · Esc kapat</p>
        </>
      )}
    </dialog>
  );
}
