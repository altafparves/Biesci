"use client";

// The list of workspaces: live from FastAPI, or the browser's saved copy when it cannot be reached.
import { useCallback, useEffect, useRef, useState } from "react";
import {
  createWorkspaceRemote,
  deleteWorkspaceRemote,
  errorMessage,
  isOffline,
  listWorkspaces,
  renameWorkspaceRemote,
} from "./api";
import { mockWorkspaces } from "./mock";
import { currentSessionKey, useSessionKey } from "./session";
import type { Workspace } from "./types";
import { stashPendingUpload } from "./pendingUpload";
import { createWorkspace, useWorkspaces } from "./workspaceStore";

type Result = { session: string } & (
  | { status: "live"; workspaces: Workspace[] }
  | { status: "offline" }
  | { status: "error"; message: string }
);

async function load(): Promise<Result> {
  try {
    const workspaces = await listWorkspaces();
    return { session: currentSessionKey(), status: "live", workspaces };
  } catch (error) {
    const session = currentSessionKey();
    return isOffline(error)
      ? { session, status: "offline" }
      : { session, status: "error", message: errorMessage(error) };
  }
}

export function useWorkspaceList() {
  const session = useSessionKey();
  const local = useWorkspaces(mockWorkspaces);
  const [result, setResult] = useState<Result | null>(null);

  // Only the newest request may update the list. Without this, a slow older answer (for example the first
  // load, still waiting while papers are processed) could arrive late and bring back a deleted or
  // renamed workspace.
  const requestId = useRef(0);
  const reload = useCallback(async () => {
    const mine = ++requestId.current;
    const next = await load();
    if (mine === requestId.current) setResult(next);
  }, []);

  useEffect(() => {
    if (session === null) return;
    void reload();
  }, [session, reload]);

  // Coming back to the page (browser Back restores it as it was, switching tabs) shows what it last
  // knew, so fetch again instead of trusting that copy.
  useEffect(() => {
    if (session === null) return;
    const refresh = () => void reload();
    const onPageShow = (event: PageTransitionEvent) => event.persisted && refresh();
    const onVisible = () => document.visibilityState === "visible" && refresh();
    window.addEventListener("pageshow", onPageShow);
    document.addEventListener("visibilitychange", onVisible);
    return () => {
      window.removeEventListener("pageshow", onPageShow);
      document.removeEventListener("visibilitychange", onVisible);
    };
  }, [session, reload]);

  // Shows a change at once; the reload after the request makes the list match the server again.
  const showNow = (change: (list: Workspace[]) => Workspace[]) => {
    requestId.current++; // an answer already on its way no longer reflects this change
    setResult((prev) => (prev && prev.status === "live" ? { ...prev, workspaces: change(prev.workspaces) } : prev));
  };

  // An answer that belongs to a previous user is ignored.
  const current = result && result.session === session ? result : null;
  const status = current?.status ?? "loading";
  const workspaces =
    current?.status === "live" ? current.workspaces : current?.status === "offline" ? local.workspaces : [];

  // Returns the new id at once. Chosen files are not uploaded here: they wait for the workspace page,
  // which uploads them while showing progress, so the user is never stuck in the dialog.
  async function create(name: string, files: File[]): Promise<{ id: string }> {
    if (status === "offline") {
      const created = createWorkspace(
        name,
        files.map((f) => f.name),
      );
      local.update((list) => [created, ...list]);
      return { id: created.id };
    }
    const created = await createWorkspaceRemote(name);
    stashPendingUpload(created.id, files);
    return { id: created.id };
  }

  async function rename(id: string, name: string) {
    if (status === "offline") {
      local.update((list) => list.map((w) => (w.id === id ? { ...w, name } : w)));
      return;
    }
    showNow((list) => list.map((w) => (w.id === id ? { ...w, name } : w)));
    try {
      await renameWorkspaceRemote(id, name);
    } finally {
      await reload();
    }
  }

  async function remove(id: string) {
    if (status === "offline") {
      local.update((list) => list.filter((w) => w.id !== id));
      return;
    }
    showNow((list) => list.filter((w) => w.id !== id));
    try {
      await deleteWorkspaceRemote(id);
    } finally {
      await reload();
    }
  }

  return {
    status,
    error: current?.status === "error" ? current.message : null,
    workspaces,
    reload,
    create,
    rename,
    remove,
  };
}
