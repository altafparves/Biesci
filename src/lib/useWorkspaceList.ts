"use client";

// The list of workspaces: live from FastAPI, or the browser's saved copy when it cannot be reached.
import { useCallback, useEffect, useState } from "react";
import {
  createWorkspaceRemote,
  deleteWorkspaceRemote,
  errorMessage,
  isOffline,
  listWorkspaces,
  renameWorkspaceRemote,
  uploadSourceFiles,
} from "./api";
import { mockWorkspaces } from "./mock";
import { currentSessionKey, useSessionKey } from "./session";
import type { Workspace } from "./types";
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

  const reload = useCallback(async () => setResult(await load()), []);

  useEffect(() => {
    if (session === null) return;
    let cancelled = false;
    void load().then((next) => {
      if (!cancelled) setResult(next);
    });
    return () => {
      cancelled = true;
    };
  }, [session]);

  // An answer that belongs to a previous user is ignored.
  const current = result && result.session === session ? result : null;
  const status = current?.status ?? "loading";
  const workspaces =
    current?.status === "live" ? current.workspaces : current?.status === "offline" ? local.workspaces : [];

  // Returns the new id, plus a message when the workspace was made but its files did not arrive.
  async function create(name: string, files: File[]): Promise<{ id: string; uploadError?: string }> {
    if (status === "offline") {
      const created = createWorkspace(
        name,
        files.map((f) => f.name),
      );
      local.update((list) => [created, ...list]);
      return { id: created.id };
    }
    const created = await createWorkspaceRemote(name);
    let uploadError: string | undefined;
    if (files.length > 0) {
      try {
        await uploadSourceFiles(created.id, files);
      } catch (error) {
        uploadError = errorMessage(error);
      }
    }
    await reload();
    return { id: created.id, uploadError };
  }

  async function rename(id: string, name: string) {
    if (status === "offline") {
      local.update((list) => list.map((w) => (w.id === id ? { ...w, name } : w)));
      return;
    }
    await renameWorkspaceRemote(id, name);
    await reload();
  }

  async function remove(id: string) {
    if (status === "offline") {
      local.update((list) => list.filter((w) => w.id !== id));
      return;
    }
    await deleteWorkspaceRemote(id);
    await reload();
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
