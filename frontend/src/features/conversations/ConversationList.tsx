import { strings } from "@/lib/strings";
import { useState } from "react";
import { Link } from "react-router-dom";
import { Ellipsis } from "lucide-react";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogTitle,
  DialogClose,
  Menu,
  MenuContent,
  MenuItem,
  MenuTrigger,
} from "@/components/ui/Menu";
import type { Conversation } from "@/components/layout/sidebarData";
import { groups, groupFor } from "./group";

interface Props {
  rows: Conversation[];
  search: string;
  active?: string;
  busy: boolean;
  close: () => void;
  rename: (id: string, title: string) => Promise<void>;
  remove: (id: string) => Promise<void>;
}
export function ConversationList({
  rows,
  search,
  active,
  busy,
  close,
  rename,
  remove,
}: Props) {
  const [edit, setEdit] = useState<{
    row: Conversation;
    action: "rename" | "delete";
  } | null>(null);
  const [title, setTitle] = useState("");
  const filtered = rows.filter((c) =>
    c.title
      .toLocaleLowerCase("tr")
      .includes(search.trim().toLocaleLowerCase("tr")),
  );
  return (
    <section aria-label={strings.chats}>
      <h2 className="glass-pill">{strings.chats}</h2>
      {!filtered.length && (
        <p className="quiet">{search ? strings.noMatch : strings.noChats}</p>
      )}
      {groups.map((group) => {
        const items = filtered.filter((c) => groupFor(c.updated_at) === group);
        return (
          items.length > 0 && (
            <div key={group}>
              <h3>{group}</h3>
              {items.map((c) => (
                <div
                  className="conversation-row"
                  key={c.id}
                  data-current={c.id === active}
                >
                  <Link
                    to={"/chat/" + c.id}
                    onClick={close}
                    title={c.title}
                    aria-current={c.id === active ? "page" : undefined}
                  >
                    {c.title}
                  </Link>
                  <Menu>
                    <MenuTrigger asChild>
                      <button
                        className="row-menu"
                        aria-label={c.title + " işlemleri"}
                      >
                        <Ellipsis size={18} />
                      </button>
                    </MenuTrigger>
                    <MenuContent>
                      <MenuItem
                        onSelect={() => {
                          setEdit({ row: c, action: "rename" });
                          setTitle(c.title);
                        }}
                      >
                        {strings.rename}
                      </MenuItem>
                      <MenuItem
                        onSelect={() => {
                          const a = document.createElement("a");
                          a.href =
                            "/api/conversations/" +
                            encodeURIComponent(c.id) +
                            "/export";
                          a.download = "sohbet.md";
                          a.click();
                        }}
                      >
                        {strings.download}
                      </MenuItem>
                      <MenuItem
                        destructive
                        onSelect={() => setEdit({ row: c, action: "delete" })}
                      >
                        {strings.remove}
                      </MenuItem>
                    </MenuContent>
                  </Menu>
                </div>
              ))}
            </div>
          )
        );
      })}
      <Dialog
        open={!!edit}
        onOpenChange={(open) => {
          if (!open) setEdit(null);
        }}
      >
        <DialogContent>
          <DialogTitle>
            {edit?.action === "delete"
              ? strings.confirmDelete
              : strings.renameChat}
          </DialogTitle>
          <DialogDescription>{edit?.row.title}</DialogDescription>
          <form
            onSubmit={async (e) => {
              e.preventDefault();
              if (!edit) return;
              try {
                if (edit.action === "delete") await remove(edit.row.id);
                else await rename(edit.row.id, title.trim());
                setEdit(null);
              } catch {
                /* Hata bildirimini istek katmanı gösterir. */
              }
            }}
          >
            {edit?.action === "rename" && (
              <input
                aria-label={strings.chatName}
                className="edit-title"
                value={title}
                maxLength={255}
                onChange={(e) => setTitle(e.target.value)}
                required
              />
            )}
            <div className="actions">
              <DialogClose type="button">{strings.cancel}</DialogClose>
              <button
                disabled={busy || (edit?.action === "rename" && !title.trim())}
              >
                {edit?.action === "delete" ? strings.remove : strings.save}
              </button>
            </div>
          </form>
        </DialogContent>
      </Dialog>
    </section>
  );
}
