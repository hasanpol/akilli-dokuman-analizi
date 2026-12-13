import { strings } from "@/lib/strings";
import { useChatDraft } from "@/features/chat/draft";
import { useState, useEffect, useRef } from "react";
import { useNavigate } from "react-router-dom";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import {
  Plus,
  PanelLeftClose,
  PanelLeftOpen,
  Library as LibraryIcon,
  Search,
} from "lucide-react";
import { usePreferences } from "@/app/preferences";
import { Surface, Temperature } from "@/components/ui/Glass";
import { PrimaryButton, SearchInput, Select } from "@/components/ui/Controls";
import { notifyError } from "@/lib/notifyError";
import { ConversationList } from "@/features/conversations/ConversationList";
import { Library } from "@/features/documents/Library";
import { request, json } from "@/lib/api";
import {
  shortName,
  useList,
  useModels,
  states,
  type Conversation,
} from "./sidebarData";
import logo from "@/assets/brand/cu_logo.webp";

export function Sidebar({ active }: { active?: string }) {
  const [search, setSearch] = useState("");
  const { scope: draftScope, setScope: setDraftScope } = useChatDraft();
  const [mobile, setMobile] = useState(
    () =>
      typeof window !== "undefined" &&
      window.matchMedia("(max-width:767px)").matches,
  );
  const [open, setOpen] = useState(false);
  const dialog = useRef<HTMLDialogElement>(null);
  const panel = useRef<HTMLDivElement>(null);
  const prefs = usePreferences();
  const rail = !mobile && prefs.rail;
  const client = useQueryClient();
  const navigate = useNavigate();
  const conversations = useList<Conversation>("conversations");
  const models = useModels();
  const current = conversations.data?.find((c) => c.id === active);
  const scope = current?.scope ?? draftScope;
  const model = current?.model_id ?? prefs.model;
  useEffect(() => {
    const media = window.matchMedia("(max-width:767px)");
    const resize = () => {
      setMobile(media.matches);
      setOpen(false);
    };
    media.addEventListener("change", resize);
    const hotkey = (e: KeyboardEvent) => {
      if (e.ctrlKey && e.key.toLowerCase() === "b") {
        e.preventDefault();
        if (media.matches) setOpen((x) => !x);
        else usePreferences.getState().setRail(!usePreferences.getState().rail);
      }
    };
    window.addEventListener("keydown", hotkey);
    return () => {
      media.removeEventListener("change", resize);
      window.removeEventListener("keydown", hotkey);
    };
  }, []);
  useEffect(() => {
    if (mobile && open) dialog.current?.showModal();
    else dialog.current?.close();
  }, [mobile, open]);
  const mutation = useMutation({
    mutationFn: async (fn: () => Promise<void>) => fn(),
    onSuccess: () => client.invalidateQueries({ queryKey: ["conversations"] }),
    onError: notifyError,
  });
  const update = (id: string, body: object) =>
    request("/conversations/" + encodeURIComponent(id), json("PATCH", body));
  const changeScope = (ids: string[]) => {
    if (current)
      mutation.mutate(async () => {
        await update(current.id, { scope: ids });
      });
    else setDraftScope(ids);
  };
  const create = () =>
    mutation.mutate(async () => {
      const c = await request<Conversation>(
        "/conversations",
        json("POST", { scope, model_id: model }),
      );
      navigate("/chat/" + c.id);
      setOpen(false);
    });
  const toggle = () => {
    if (mobile) setOpen((v) => !v);
    else prefs.setRail(!rail);
  };
  const jump = (selector: string) => {
    prefs.setRail(false);
    requestAnimationFrame(() =>
      panel.current?.querySelector<HTMLElement>(selector)?.focus(),
    );
  };
  const body = (
    <Surface className="sidebar-surface rounded-[24px]">
      <div ref={panel} className="panel-body" data-rail={rail}>
        <header className="brand">
          <img src={logo} alt={strings.university} />
          <strong>{strings.name}</strong>
        </header>
        <button
          className="toggle-side"
          onClick={toggle}
          title={strings.sidebarShortcut}
          aria-label={rail ? strings.expand : strings.collapse}
        >
          {rail ? <PanelLeftOpen /> : <PanelLeftClose />}
        </button>
        <PrimaryButton
          icon={<Plus size={18} />}
          aria-label={strings.newChat}
          title={strings.newChat}
          disabled={mutation.isPending}
          onClick={create}
        >
          {rail ? null : strings.newChat}
        </PrimaryButton>
        {rail && (
          <div className="rail-tools">
            <button
              title={strings.search}
              aria-label={strings.search}
              onClick={() => jump("input")}
            >
              <Search />
            </button>
            <button
              title={strings.library}
              aria-label={strings.library}
              onClick={() => jump(".library-target")}
            >
              <LibraryIcon />
            </button>
          </div>
        )}
        <div className="panel-content" inert={rail} aria-hidden={rail}>
          <SearchInput
            start={<Search size={16} />}
            value={search}
            onValueChange={setSearch}
          />
          <div className="lists">
            {conversations.isPending && <p>{strings.loadingChats}</p>}
            {conversations.error && (
              <p role="alert">{conversations.error.message}</p>
            )}
            {conversations.data && (
              <ConversationList
                rows={conversations.data}
                search={search}
                active={active}
                busy={mutation.isPending}
                close={() => setOpen(false)}
                rename={(id, title) =>
                  mutation.mutateAsync(async () => {
                    await update(id, { title });
                  })
                }
                remove={(id) =>
                  mutation.mutateAsync(async () => {
                    await request("/conversations/" + encodeURIComponent(id), {
                      method: "DELETE",
                    });
                    if (active === id) navigate("/chat");
                  })
                }
              />
            )}
            <div tabIndex={-1} className="library-target">
              <Library
                scope={scope}
                onScope={changeScope}
                disabled={mutation.isPending}
              />
            </div>
          </div>
          <div className="model-settings">
            {models.error && <p role="alert">{models.error.message}</p>}
            <Select
              label={strings.model}
              value={model}
              placeholder={strings.pickModel}
              disabled={!models.data?.length || mutation.isPending}
              options={(models.data ?? []).map((m) => ({
                value: m.id,
                label: (
                  <span
                    title={[m.label, states[m.state], m.note]
                      .filter(Boolean)
                      .join(" · ")}
                  >
                    <i
                      className={"dot " + m.state}
                      role="img"
                      aria-label={states[m.state]}
                    />
                    {shortName(m.label)}
                  </span>
                ),
              }))}
              onValueChange={(id) => {
                if (id)
                  mutation.mutate(async () => {
                    if (current) await update(current.id, { model_id: id });
                    prefs.setModel(id);
                  });
              }}
            />
            {model === "bilge-9b" && <small>{strings.bilgeCredit}</small>}
            <Temperature
              value={prefs.temperature}
              onChange={prefs.setTemperature}
            />
          </div>
        </div>
      </div>
    </Surface>
  );
  if (mobile)
    return (
      <>
        <button
          className="drawer-open"
          title={strings.openMenu}
          aria-label={strings.openMenu}
          onClick={() => setOpen(true)}
        >
          <PanelLeftOpen />
        </button>
        <dialog
          className="side-drawer"
          aria-label={strings.sidebar}
          ref={dialog}
          onClose={() => setOpen(false)}
          onClick={(e) => {
            if (e.target === dialog.current) setOpen(false);
          }}
        >
          {open && body}
        </dialog>
      </>
    );
  return (
    <aside className="side-slot" aria-label={strings.sidebar}>
      {body}
    </aside>
  );
}
