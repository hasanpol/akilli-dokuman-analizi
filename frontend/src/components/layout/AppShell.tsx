import { lazy, Suspense, useLayoutEffect, useRef, useState } from "react";
import { useLocation, useParams } from "react-router-dom";
import { Sidebar } from "./Sidebar";
import { usePreferences } from "@/app/preferences";
import { Topbar } from "./Topbar";
import type { Page } from "@/app/pages";
import { strings } from "@/lib/strings";
import { Notifications } from "@/components/ui/Controls";
import { SourceViewer } from "@/features/sources/SourceViewer";
import { CommandPalette } from "./CommandPalette";
import { useSourceViewer } from "@/features/sources/viewerStore";
const ChatPage = lazy(() =>
  import("@/features/chat/ChatPage").then((m) => ({ default: m.ChatPage })),
);
const DocumentsPage = lazy(() =>
  import("@/features/documents/DocumentsPage").then((m) => ({
    default: m.DocumentsPage,
  })),
);
const DocumentDetail = lazy(() =>
  import("@/features/documents/DocumentDetail").then((m) => ({
    default: m.DocumentDetail,
  })),
);
const LabPage = lazy(() =>
  import("@/features/lab/LabPage").then((m) => ({ default: m.LabPage })),
);

export function AppShell({ page }: { page: Page }) {
  const { pathname } = useLocation();
  const { id } = useParams();
  const rail = usePreferences((p) => p.rail);
  const viewing = useSourceViewer((s) => s.sources.length > 0);
  const positions = useRef(new Map<string, number>());
  // Sayfanın kaydırma kutusu (T6). Dokümanlar ve Laboratuvar'da <main>'in kendisidir; sohbette
  // yalnız mesaj alanıdır, yazı kutusu onun dışında kalır (F15.1).
  const [scroller, setScroller] = useState<HTMLElement | null>(null);
  const chat = page.value === "/chat";
  useLayoutEffect(() => {
    if (!scroller) return;
    scroller.scrollTop = positions.current.get(pathname) ?? 0;
    const save = () => positions.current.set(pathname, scroller.scrollTop);
    scroller.addEventListener("scroll", save, { passive: true });
    return () => scroller.removeEventListener("scroll", save);
  }, [scroller, pathname]);

  return (
    <div className="shell" data-rail={rail} data-viewer={viewing || undefined}>
      <a
        className="skip-link"
        href="#main-content"
        onClick={() => document.getElementById("main-content")?.focus()}
      >
        Ana içeriğe geç
      </a>
      <Sidebar active={chat ? id : undefined} />
      <div className="workspace">
        <Topbar page={page} route={pathname} scroller={scroller} />
        <main
          id="main-content"
          key={pathname}
          ref={chat ? undefined : setScroller}
          className={chat ? "page-frame" : "page-scroll"}
          aria-label={page.label}
          tabIndex={-1}
        >
          <Suspense
            fallback={
              <div role="status">
                <h1>{page.label}</h1>Sayfa yükleniyor…
              </div>
            }
          >
            {chat ? (
              <ChatPage
                key={id ?? "new"}
                id={id}
                scroller={scroller}
                scrollerRef={setScroller}
              />
            ) : page.value === "/documents" ? (
              id ? (
                <DocumentDetail key={id} id={id} />
              ) : (
                <DocumentsPage />
              )
            ) : (
              <LabPage />
            )}
          </Suspense>
        </main>
        {/* Sohbette imza, yazı kutusunun altındaki satırdadır. */}
        {!chat && <footer>{strings.credit}</footer>}
      </div>
      <SourceViewer />
      <CommandPalette />
      <Notifications />
    </div>
  );
}
