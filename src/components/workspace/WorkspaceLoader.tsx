"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { ApiError, errorMessage, getWorkspace, isOffline } from "@/lib/api";
import { mockWorkspaces } from "@/lib/mock";
import { currentSessionKey, useSessionKey } from "@/lib/session";
import type { Workspace } from "@/lib/types";
import { useWorkspaces } from "@/lib/workspaceStore";
import { WorkspaceView } from "./WorkspaceView";

type Result = { session: string } & (
  | { status: "live"; workspace: Workspace }
  | { status: "offline" }
  | { status: "error"; title: string; message: string }
);

async function load(id: string): Promise<Result> {
  try {
    const workspace = await getWorkspace(id);
    return { session: currentSessionKey(), status: "live", workspace };
  } catch (error) {
    const session = currentSessionKey();
    if (isOffline(error)) return { session, status: "offline" };
    const missing = error instanceof ApiError && error.status === 404;
    return {
      session,
      status: "error",
      title: missing ? "Workspace not found" : "Could not open this workspace",
      message: missing ? "It does not exist, or it belongs to another account." : errorMessage(error),
    };
  }
}

export function WorkspaceLoading() {
  return (
    <main className="min-h-screen px-8 py-10">
      <p role="status" className="text-[15px] text-muted">
        Loading workspace…
      </p>
    </main>
  );
}

function Problem({ title, message }: { title: string; message: string }) {
  return (
    <main className="mx-auto max-w-xl px-8 py-24 text-center">
      <h1 className="font-serif text-[32px]">{title}</h1>
      <p className="mt-2 text-[15px] text-muted">{message}</p>
      <Link href="/" className="mt-6 inline-block rounded-full bg-brand px-6 py-2.5 text-[15px] text-white">
        Back to Home
      </Link>
    </main>
  );
}

export function WorkspaceLoader({ id }: { id: string }) {
  const session = useSessionKey();
  const local = useWorkspaces(mockWorkspaces);
  const [result, setResult] = useState<Result | null>(null);

  useEffect(() => {
    if (session === null) return;
    let cancelled = false;
    void load(id).then((next) => {
      if (!cancelled) setResult(next);
    });
    return () => {
      cancelled = true;
    };
  }, [id, session]);

  // A failed refresh throws and leaves what is on screen untouched.
  const refresh = useCallback(async () => {
    const workspace = await getWorkspace(id);
    setResult({ session: currentSessionKey(), status: "live", workspace });
  }, [id]);

  if (!result || result.session !== session) return <WorkspaceLoading />;
  if (result.status === "error") return <Problem title={result.title} message={result.message} />;
  if (result.status === "live") return <WorkspaceView ws={result.workspace} onRefresh={refresh} />;

  const saved = local.workspaces.find((w) => w.id === id);
  if (!saved) {
    return <Problem title="Server unreachable" message="This workspace is not saved in this browser." />;
  }
  return <WorkspaceView ws={saved} onRefresh={refresh} offline />;
}
