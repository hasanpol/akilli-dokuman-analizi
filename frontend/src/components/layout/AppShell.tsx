import { useLayoutEffect, useRef } from "react";
import { Link, useLocation } from "react-router-dom";
import { FileText, FlaskConical, MessagesSquare } from "lucide-react";
import { pages, type Page } from "@/app/pages";
import { strings } from "@/lib/strings";
import { Notifications } from "@/components/ui/Controls";
import logo from "@/assets/brand/cu_logo.webp";

const icons = { "/chat": MessagesSquare, "/documents": FileText, "/lab": FlaskConical };

export function AppShell({ page }: { page: Page }) {
  const { pathname } = useLocation();
  const positions = useRef(new Map<string, number>());
  const scrollRef = useRef<HTMLElement>(null);
  useLayoutEffect(() => {
    const element = scrollRef.current!;
    element.scrollTop = positions.current.get(pathname) ?? 0;
    const offsets = positions.current;
    return () => { offsets.set(pathname, element.scrollTop); };
  }, [pathname]);

  const Icon = icons[page.value];
  return <div className="shell">
    <aside className="side-slot"><img src={logo} alt="Çukurova Üniversitesi" width="48" /></aside>
    <div className="workspace">
      <nav aria-label={strings.navigation}>{pages.map(p =>
        <Link key={p.value} to={p.value} aria-current={page===p?"page":undefined}>{p.label}</Link>)}</nav>
      <main key={pathname} ref={scrollRef} className="page-scroll" aria-label={page.label} tabIndex={-1}>
        <section className="page-heading">
          <Icon size={36} strokeWidth={1.4} aria-hidden />
          <p>{strings.name}</p><h1>{page.label}</h1>
        </section>
      </main>
      <footer>{strings.credit}</footer>
    </div>
    <Notifications />
  </div>;
}
