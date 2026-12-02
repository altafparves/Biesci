"use client";

import Link from "next/link";
import { useCallback, useState, useSyncExternalStore } from "react";
import { getWorkspace } from "@/lib/api";
import type { Workspace } from "@/lib/types";
import { useWorkspaces } from "@/lib/workspaceStore";
import { AccountMenu } from "@/components/AccountMenu";
import { SourcesPanel } from "./SourcesPanel";
import { TopicMap } from "./TopicMap";
import { LecturerDossier } from "./LecturerDossier";
import { ExamPrediction } from "./ExamPrediction";
import { EmptyWorkspaceState } from "./EmptyWorkspaceState";
import { PracticeSet } from "./PracticeSet";
import { StudioPanel } from "./StudioPanel";

const NO_WORKSPACES: Workspace[] = [];
const subscribeNothing = () => () => {};

export function WorkspaceView({ ws }: { ws: Workspace }) {
  const [workspace, setWorkspace] = useState<Workspace>(ws);

  const refreshWorkspace = useCallback(async () => {
    const updated = await getWorkspace(ws.id);
    if (updated) setWorkspace(updated);
  }, [ws.id]);

  // Nothing has been generated for a workspace until it has at least one kind of insight.
  const hasInsights =
    workspace.topicMap.length +
      workspace.dossiers.length +
      workspace.predictions.length +
      workspace.practiceSet.length >
    0;

  return (
    <main className="min-h-screen px-8 py-10">
      <header className="mb-8 flex items-center gap-5">
        <Link href="/" className="rounded-full bg-surface px-5 py-2.5 text-[15px] shadow-sm">
          ← Home
        </Link>
        <h1 className="font-serif text-[28px]">{workspace.name}</h1>
        <div className="ml-auto">
          <AccountMenu />
        </div>
      </header>
      <div className="grid items-start gap-6 lg:grid-cols-[320px_1fr_320px]">
        <SourcesPanel ws={workspace} onRefresh={refreshWorkspace} />
        <div className="space-y-6">
          {!hasInsights ? (
            <EmptyWorkspaceState />
          ) : (
            <>
              {workspace.topicMap.length > 0 && <TopicMap ws={workspace} />}
              <LecturerDossier dossiers={workspace.dossiers} />
              <ExamPrediction ws={workspace} />
              <PracticeSet questions={workspace.practiceSet} workspaceId={workspace.id} />
            </>
          )}
        </div>
        <StudioPanel ws={workspace} onRefresh={refreshWorkspace} />
      </div>
    </main>
  );
}

// A workspace created on the Home screen only exists in this browser, so it is looked up client side.
export function LocalWorkspace({ id }: { id: string }) {
  const { workspaces } = useWorkspaces(NO_WORKSPACES);
  const ready = useSyncExternalStore(subscribeNothing, () => true, () => false);
  const ws = workspaces.find((w) => w.id === id);

  if (ws) return <WorkspaceView ws={ws} />;
  if (!ready) return <main className="min-h-screen" />;

  return (
    <main className="mx-auto max-w-xl px-8 py-24 text-center">
      <h1 className="font-serif text-[32px]">Workspace not found</h1>
      <p className="mt-2 text-[15px] text-muted">
        This workspace does not exist, or it was created in another browser.
      </p>
      <Link href="/" className="mt-6 inline-block rounded-full bg-brand px-6 py-2.5 text-[15px] text-white">
        Back to Home
      </Link>
    </main>
  );
}
