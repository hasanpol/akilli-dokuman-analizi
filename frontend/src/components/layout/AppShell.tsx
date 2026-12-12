import { useLayoutEffect, useRef } from "react";
import { useLocation, useParams } from "react-router-dom";
import { Sidebar } from "./Sidebar";
import { usePreferences } from "@/app/preferences";
import { Topbar } from "./Topbar";
import { FileText, FlaskConical, MessagesSquare } from "lucide-react";
import type { Page } from "@/app/pages";
import { strings } from "@/lib/strings";
import { Notifications } from "@/components/ui/Controls";
import { ChatPage } from "@/features/chat/ChatPage";
import {DocumentsPage} from "@/features/documents/DocumentsPage";
import {DocumentDetail} from "@/features/documents/DocumentDetail";

const icons = {
  "/chat": MessagesSquare,
  "/documents": FileText,
  "/lab": FlaskConical,
};

export function AppShell({ page }: { page: Page }) {
  const { pathname } = useLocation();
  const { id } = useParams();
  const rail = usePreferences((p) => p.rail);
  const positions = useRef(new Map<string, number>());
  const scrollRef = useRef<HTMLElement>(null);
  useLayoutEffect(() => {
    const element = scrollRef.current!;
    element.scrollTop = positions.current.get(pathname) ?? 0;
  }, [pathname]);

  const Icon = icons[page.value];
  return (
    <div className="shell" data-rail={rail}>
      <Sidebar active={page.value === "/chat" ? id : undefined} />
      <div className="workspace">
        <Topbar page={page} route={pathname} scrollRef={scrollRef} />
        <main
          key={pathname}
          ref={scrollRef}
          onScroll={(e) =>
            positions.current.set(pathname, e.currentTarget.scrollTop)
          }
          className="page-scroll"
          aria-label={page.label}
          tabIndex={-1}
        >
          {page.value === "/chat" ? (
            <ChatPage key={id ?? "new"} id={id} scrollRef={scrollRef} />
          ) : page.value === "/documents" ? id?<DocumentDetail key={id} id={id}/>:<DocumentsPage/> : (
            <section className="page-heading">
              <Icon size={36} strokeWidth={1.4} aria-hidden />
              <p>{strings.name}</p>
              <h1>{page.label}</h1>
            </section>
          )}
        </main>
        <footer>{strings.credit}</footer>
      </div>
      <Notifications />
    </div>
  );
}
