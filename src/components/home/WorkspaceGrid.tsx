"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState, useSyncExternalStore } from "react";
import { errorMessage } from "@/lib/api";
import type { Workspace } from "@/lib/types";
import { useWorkspaceList } from "@/lib/useWorkspaceList";
import { NewWorkspaceDialog } from "./NewWorkspaceDialog";

const badgeTints = ["bg-bg text-brand", "bg-warn-bg text-ink", "bg-success-bg text-[#1f7a46]", "bg-danger-bg text-[#b3392f]"];

type ViewMode = "grid" | "list";
const VIEW_KEY = "biesci:workspace-view:v1";
const VIEW_EVENT = "biesci:workspace-view-changed";

function subscribeView(onChange: () => void) {
  window.addEventListener("storage", onChange);
  window.addEventListener(VIEW_EVENT, onChange);
  return () => {
    window.removeEventListener("storage", onChange);
    window.removeEventListener(VIEW_EVENT, onChange);
  };
}

function readView(): ViewMode {
  try {
    return window.localStorage.getItem(VIEW_KEY) === "list" ? "list" : "grid";
  } catch {
    return "grid";
  }
}

// The chosen layout survives reloads; the server render always starts as "grid".
function useViewMode() {
  const view = useSyncExternalStore(subscribeView, readView, () => "grid" as ViewMode);
  function setView(next: ViewMode) {
    try {
      window.localStorage.setItem(VIEW_KEY, next);
    } catch {
      // Not persisted; the choice still applies until the next reload.
    }
    window.dispatchEvent(new Event(VIEW_EVENT));
  }
  return [view, setView] as const;
}

const iconProps = {
  "aria-hidden": true,
  viewBox: "0 0 24 24",
  className: "h-[18px] w-[18px]",
  fill: "none",
  stroke: "currentColor",
  strokeWidth: 2,
  strokeLinecap: "round" as const,
  strokeLinejoin: "round" as const,
};

function GridIcon() {
  return (
    <svg {...iconProps}>
      <rect x="3.5" y="3.5" width="7" height="7" rx="1.5" />
      <rect x="13.5" y="3.5" width="7" height="7" rx="1.5" />
      <rect x="3.5" y="13.5" width="7" height="7" rx="1.5" />
      <rect x="13.5" y="13.5" width="7" height="7" rx="1.5" />
    </svg>
  );
}

function ListIcon() {
  return (
    <svg {...iconProps}>
      <path d="M8.5 6h12M8.5 12h12M8.5 18h12" />
      <path d="M3.5 6h.01M3.5 12h.01M3.5 18h.01" strokeWidth={3} />
    </svg>
  );
}

function PlusIcon({ className = "h-[18px] w-[18px]" }: { className?: string }) {
  return (
    <svg aria-hidden viewBox="0 0 24 24" className={className} fill="none" stroke="currentColor" strokeWidth={2.4} strokeLinecap="round">
      <path d="M12 5v14M5 12h14" />
    </svg>
  );
}

function ViewToggle({ view, onChange }: { view: ViewMode; onChange: (v: ViewMode) => void }) {
  const options: { mode: ViewMode; label: string; icon: React.ReactNode }[] = [
    { mode: "grid", label: "Grid view", icon: <GridIcon /> },
    { mode: "list", label: "List view", icon: <ListIcon /> },
  ];
  return (
    <div role="group" aria-label="Workspace layout" className="flex items-center gap-1 rounded-full bg-surface p-1 shadow-sm">
      {options.map((o) => (
        <button
          key={o.mode}
          type="button"
          aria-label={o.label}
          aria-pressed={view === o.mode}
          onClick={() => onChange(o.mode)}
          className={`flex h-10 w-12 items-center justify-center rounded-full outline-none transition focus-visible:ring-2 focus-visible:ring-brand/40 ${
            view === o.mode ? "bg-brand text-white" : "text-muted hover:bg-bg hover:text-ink"
          }`}
        >
          {o.icon}
        </button>
      ))}
    </div>
  );
}

function WorkspaceCard({
  ws,
  tint,
  view,
  onRename,
  onDelete,
}: {
  ws: Workspace;
  tint: string;
  view: ViewMode;
  onRename: (name: string) => void;
  onDelete: () => void;
}) {
  const [menuOpen, setMenuOpen] = useState(false);
  const [renaming, setRenaming] = useState(false);
  const [draft, setDraft] = useState(ws.name);

  function finishRename() {
    const name = draft.trim();
    if (name && name !== ws.name) onRename(name);
    else setDraft(ws.name);
    setRenaming(false);
  }

  const optionsMenu = (
    <div
      className={`relative ${menuOpen ? "z-20" : "z-10"}`} // above the card's stretched link
      onBlur={(e) => {
        if (!e.currentTarget.contains(e.relatedTarget)) setMenuOpen(false);
      }}
    >
      <button
        type="button"
        aria-label={`Options for ${ws.name}`}
        aria-expanded={menuOpen}
        onClick={() => setMenuOpen((v) => !v)}
        className="rounded-full px-2 py-1 text-lg leading-none text-muted hover:bg-bg"
      >
        •••
      </button>
      {menuOpen && (
        <ul className="absolute right-0 top-full z-10 mt-1 w-36 rounded-xl bg-surface p-1.5 text-[15px] shadow-lg ring-1 ring-line/50">
          <li>
            <button
              type="button"
              onClick={() => {
                setMenuOpen(false);
                setDraft(ws.name);
                setRenaming(true);
              }}
              className="w-full rounded-lg px-3 py-2 text-left hover:bg-bg"
            >
              Rename
            </button>
          </li>
          <li>
            <button
              type="button"
              onClick={() => {
                setMenuOpen(false);
                onDelete();
              }}
              className="w-full rounded-lg px-3 py-2 text-left text-[#b3392f] hover:bg-danger-bg"
            >
              Delete
            </button>
          </li>
        </ul>
      )}
    </div>
  );

  const isList = view === "list";
  const title = renaming ? (
    <input
      aria-label="Workspace name"
      value={draft}
      autoFocus
      onChange={(e) => setDraft(e.target.value)}
      onBlur={finishRename}
      onKeyDown={(e) => {
        if (e.key === "Enter") finishRename();
        if (e.key === "Escape") {
          setDraft(ws.name);
          setRenaming(false);
        }
      }}
      className={`block w-full rounded-lg border border-brand/40 px-2 py-1 font-serif ${isList ? "text-[19px]" : "mt-4 text-[22px]"}`}
    />
  ) : (
    <Link
      href={`/w/${ws.id}`}
      className={`block font-serif leading-tight after:absolute after:inset-0 after:content-[''] ${
        isList ? "truncate text-[19px] after:rounded-[20px]" : "mt-4 text-[22px] after:rounded-[24px]"
      }`}
    >
      {ws.name}
    </Link>
  );

  if (isList) {
    return (
      <li className="relative flex items-center gap-4 rounded-[20px] bg-surface px-5 py-3.5 shadow-sm transition hover:shadow-md">
        <span className={`flex h-10 w-10 shrink-0 items-center justify-center rounded-full text-base ${tint}`}>▤</span>
        <div className="min-w-0 flex-1">{title}</div>
        <span className="hidden w-32 shrink-0 text-[15px] sm:block">{ws.questionCount} questions</span>
        <span className="hidden w-48 shrink-0 text-[13px] text-muted md:block">Last activity: {ws.lastActivity}</span>
        {optionsMenu}
      </li>
    );
  }

  return (
    <li className="relative rounded-[24px] bg-surface p-5 shadow-sm">
      <div className="flex items-start justify-between">
        <span className={`flex h-11 w-11 items-center justify-center rounded-full text-lg ${tint}`}>▤</span>
        {optionsMenu}
      </div>
      {title}
      <p className="mt-2 text-[15px]">{ws.questionCount} questions</p>
      <p className="text-[11px] text-muted">Last activity: {ws.lastActivity}</p>
    </li>
  );
}

export function WorkspaceGrid() {
  const router = useRouter();
  const { status, error, workspaces, reload, create, rename, remove } = useWorkspaceList();
  const [dialogOpen, setDialogOpen] = useState(false);
  const [creating, setCreating] = useState(false);
  const [notice, setNotice] = useState<string | null>(null);
  const [view, setView] = useViewMode();
  const [createError, setCreateError] = useState<string | null>(null);

  function openDialog() {
    setCreateError(null);
    setDialogOpen(true);
  }

  async function handleCreate(name: string, files: File[]) {
    setCreating(true);
    setCreateError(null);
    setNotice(null);
    try {
      const created = await create(name, files);
      setDialogOpen(false);
      router.push(`/w/${created.id}`); // the workspace page uploads the files and shows progress
    } catch (cause) {
      setCreateError(errorMessage(cause));
    } finally {
      setCreating(false);
    }
  }

  async function attempt(action: () => Promise<void>) {
    setNotice(null);
    try {
      await action();
    } catch (cause) {
      setNotice(errorMessage(cause));
    }
  }

  function handleDelete(ws: Workspace) {
    if (window.confirm(`Delete "${ws.name}"? This removes the workspace and its papers.`)) {
      void attempt(() => remove(ws.id));
    }
  }

  return (
    <main className="px-8 pb-16 pt-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="font-serif text-[40px] leading-tight">Your workspaces</h1>
          <p className="text-[15px] text-muted">One workspace per course. Pick up where you left off.</p>
        </div>
        <div className="flex items-center gap-3">
          <ViewToggle view={view} onChange={setView} />
          <button
            type="button"
            onClick={openDialog}
            disabled={status === "loading" || status === "error"}
            className="flex h-12 items-center gap-2 rounded-full bg-accent pl-4 pr-6 text-[15px] font-medium text-ink shadow-sm outline-none transition hover:brightness-95 focus-visible:ring-2 focus-visible:ring-ink/30 focus-visible:ring-offset-2 disabled:cursor-not-allowed disabled:opacity-50"
          >
            <PlusIcon />
            New workspace
          </button>
        </div>
      </div>

      {status === "loading" && (
        <p role="status" className="mt-6 text-[15px] text-muted">
          Loading your workspaces…
        </p>
      )}
      {status === "offline" && (
        <p role="status" className="mt-6 rounded-2xl bg-warn-bg px-4 py-3 text-[13px]">
          Cannot reach the server. Showing data saved in this browser; changes stay on this device.
        </p>
      )}
      {(error || notice) && (
        <p role="alert" className="mt-6 rounded-2xl bg-danger-bg px-4 py-3 text-[13px] text-[#b3392f]">
          {error ?? notice}{" "}
          {error && (
            <button type="button" onClick={() => void reload()} className="underline">
              Try again
            </button>
          )}
        </p>
      )}

      <ul
        className={
          view === "list" ? "mt-8 flex flex-col gap-3" : "mt-8 grid gap-5 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4"
        }
      >
        {view === "grid" && (
        <li>
          <button
            type="button"
            onClick={openDialog}
            disabled={status === "loading" || status === "error"}
            className="flex h-full min-h-44 w-full flex-col items-start justify-between rounded-[24px] border-2 border-dashed border-brand bg-bg p-5 text-left"
          >
            <span className="flex h-11 w-11 items-center justify-center rounded-full bg-accent text-ink">
              <PlusIcon className="h-6 w-6" />
            </span>
            <span>
              <span className="block font-serif text-[22px]">New workspace</span>
              <span className="block text-[15px] text-muted">Add a course and upload papers</span>
            </span>
          </button>
        </li>
        )}
        {workspaces.map((ws, i) => (
          <WorkspaceCard
            key={ws.id}
            ws={ws}
            tint={badgeTints[i % badgeTints.length]}
            view={view}
            onRename={(name) => void attempt(() => rename(ws.id, name))}
            onDelete={() => handleDelete(ws)}
          />
        ))}
      </ul>

      {dialogOpen && (
        <NewWorkspaceDialog
          busy={creating}
          error={createError}
          onClose={() => !creating && setDialogOpen(false)}
          onCreate={handleCreate}
        />
      )}
    </main>
  );
}
