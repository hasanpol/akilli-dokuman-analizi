import { useNavigate } from "react-router-dom";
import type { RefObject } from "react";
import { useScrollDirection } from "@/hooks/useScrollDirection";
import { Surface } from "@/components/ui/Glass";
import { Tabs } from "@/components/ui/Controls";
import { pages, type Page } from "@/app/pages";
import { strings } from "@/lib/strings";

export function Topbar({ page, route, scrollRef }: {
  page: Page; route: string; scrollRef: RefObject<HTMLElement | null>;
}) {
  const hidden = useScrollDirection(scrollRef, route);
  const navigate = useNavigate();
  return <nav className="topbar" aria-label={strings.navigation} data-hidden={hidden}>
    <Surface className="top-surface rounded-full"><Tabs options={pages} value={page.value}
      onValueChange={value=>void navigate(value)} aria-label={strings.navigation} /></Surface>
  </nav>;
}
