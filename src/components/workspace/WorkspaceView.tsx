"use client";

import Link from "next/link";
import type { Workspace } from "@/lib/types";
import { AccountMenu } from "@/components/AccountMenu";
import { SourcesPanel } from "./SourcesPanel";
import { TopicMap } from "./TopicMap";
import { LecturerDossier } from "./LecturerDossier";
import { ExamPrediction } from "./ExamPrediction";
import { EmptyWorkspaceState } from "./EmptyWorkspaceState";
import { PracticeSet } from "./PracticeSet";
import { StudioPanel } from "./StudioPanel";

export function WorkspaceView({
  ws: workspace,
  onRefresh,
  offline = false,
}: {
  ws: Workspace;
  onRefresh: () => Promise<void>;
  offline?: boolean;
}) {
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
      {offline && (
        <p role="status" className="mb-6 rounded-2xl bg-warn-bg px-4 py-3 text-[13px]">
          Cannot reach the server. You are seeing data saved in this browser; changes will not be saved.
        </p>
      )}
      <div className="grid items-start gap-6 lg:grid-cols-[320px_1fr_320px]">
        <SourcesPanel ws={workspace} onRefresh={onRefresh} />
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
        <StudioPanel ws={workspace} onRefresh={onRefresh} />
      </div>
    </main>
  );
}
