import { useNavigate, useParams } from "react-router-dom";
import { usePreferences } from "@/app/preferences";
import {
  shortName,
  states,
  useList,
  useModels,
  type Conversation,
} from "./sidebarData";
import { useEffect, useRef } from "react";
import { useScrollDirection } from "@/hooks/useScrollDirection";
import { Surface } from "@/components/ui/Glass";
import { Tabs } from "@/components/ui/Controls";
import { pages, type Page } from "@/app/pages";
import { strings } from "@/lib/strings";

export function Topbar({
  page,
  route,
  scroller,
}: {
  page: Page;
  route: string;
  /** Sayfanın o anki kaydırma kutusu; sayfa yüklenene kadar yok. */
  scroller: HTMLElement | null;
}) {
  const hidden = useScrollDirection(scroller, route);
  const lastRoutes = useRef(new Map<string, string>());
  useEffect(() => {
    lastRoutes.current.set(page.value, route);
  }, [page.value, route]);
  const navigate = useNavigate();
  const { id } = useParams();
  const preferred = usePreferences((p) => p.model);
  const modelId =
    useList<Conversation>("conversations").data?.find(
      (c) => page.value === "/chat" && c.id === id,
    )?.model_id ?? preferred;
  const model = useModels().data?.find((m) => m.id === modelId);
  return (
    <nav
      className="topbar"
      aria-label={strings.navigation}
      data-hidden={hidden}
    >
      <Surface className="top-surface rounded-full">
        <Tabs
          options={pages}
          value={page.value}
          onValueChange={(value) =>
            void navigate(lastRoutes.current.get(value) ?? value)
          }
          aria-label={strings.navigation}
        />
        {model && (
          <span
            className="current-model"
            title={model.label + " · " + states[model.state]}
          >
            <i className={"dot " + model.state} />
            {shortName(model.label)}
          </span>
        )}
      </Surface>
    </nav>
  );
}
