"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { errorMessage } from "@/lib/api";
import type { Workspace } from "@/lib/types";
import { useWorkspaceList } from "@/lib/useWorkspaceList";
import { NewWorkspaceDialog } from "./NewWorkspaceDialog";

const badgeTints = ["bg-bg text-brand", "bg-warn-bg text-ink", "bg-success-bg text-[#1f7a46]", "bg-danger-bg text-[#b3392f]"];

function WorkspaceCard({
  ws,
  tint,
  onRename,
  onDelete,
}: {
  ws: Workspace;
  tint: string;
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

  return (
    <li className="relative rounded-[24px] bg-surface p-5 shadow-sm">
      <div className="flex items-start justify-between">
        <span className={`flex h-11 w-11 items-center justify-center rounded-full text-lg ${tint}`}>▤</span>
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
            className="rounded-full px-2 py-1 text-lg leading-none text-muted"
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
      </div>

      {renaming ? (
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
          className="mt-4 block w-full rounded-lg border border-brand/40 px-2 py-1 font-serif text-[22px]"
        />
      ) : (
        <Link
          href={`/w/${ws.id}`}
          className="mt-4 block font-serif text-[22px] leading-tight after:absolute after:inset-0 after:rounded-[24px] after:content-['']"
        >
          {ws.name}
        </Link>
      )}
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
      if (created.uploadError) setNotice(`"${name}" was created, but its papers were not uploaded. ${created.uploadError}`);
      else router.push(`/w/${created.id}`);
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
        <button
          type="button"
          onClick={openDialog}
          disabled={status === "loading" || status === "error"}
          className="rounded-full bg-brand px-6 py-3 text-[15px] text-white disabled:opacity-50"
        >
          New workspace
        </button>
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

      <ul className="mt-8 grid gap-5 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
        <li>
          <button
            type="button"
            onClick={openDialog}
            disabled={status === "loading" || status === "error"}
            className="flex h-full min-h-44 w-full flex-col items-start justify-between rounded-[24px] border-2 border-dashed border-brand bg-bg p-5 text-left"
          >
            <span className="flex h-11 w-11 items-center justify-center rounded-full bg-accent text-2xl">+</span>
            <span>
              <span className="block font-serif text-[22px]">+ New workspace</span>
              <span className="block text-[15px] text-muted">Add a course and upload papers</span>
            </span>
          </button>
        </li>
        {workspaces.map((ws, i) => (
          <WorkspaceCard
            key={ws.id}
            ws={ws}
            tint={badgeTints[i % badgeTints.length]}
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
