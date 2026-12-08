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
    <main className="min-h-screen px-8 py-8 lg:flex lg:h-screen lg:flex-col lg:overflow-hidden">
      <header className="mb-6 flex shrink-0 items-center gap-5">
        <Link href="/" className="rounded-full bg-surface px-5 py-2.5 text-[15px] shadow-sm">
          ← Home
        </Link>
        <h1 className="font-serif text-[28px]">{workspace.name}</h1>
        <div className="ml-auto">
          <AccountMenu />
        </div>
      </header>
      {offline && (
        <p role="status" className="mb-6 shrink-0 rounded-2xl bg-warn-bg px-4 py-3 text-[13px]">
          Cannot reach the server. You are seeing data saved in this browser; changes will not be saved.
        </p>
      )}
      <div className="grid min-h-0 flex-1 items-start gap-6 lg:grid-cols-[320px_1fr_320px] lg:items-stretch">
        <div className="lg:h-full lg:overflow-y-auto lg:pr-1">
          <SourcesPanel ws={workspace} onRefresh={onRefresh} />
        </div>
        <div className="min-w-0 space-y-6 lg:h-full lg:overflow-y-auto lg:overflow-x-hidden lg:px-1">
          {!hasInsights ? (
            <EmptyWorkspaceState />
          ) : (
            <>
              {workspace.topicMap.length > 0 && <TopicMap ws={workspace} />}
              <LecturerDossier key={workspace.dossiers.map((d) => d.lecturer).join("|")} dossiers={workspace.dossiers} />
              <ExamPrediction ws={workspace} />
              <PracticeSet
                key={workspace.practiceSet.map((q) => q.id).join(",")}
                questions={workspace.practiceSet}
                workspaceId={workspace.id}
              />
            </>
          )}
        </div>
        <div className="lg:h-full lg:overflow-y-auto lg:pl-1">
          <StudioPanel ws={workspace} onRefresh={onRefresh} />
        </div>
      </div>
    </main>
  );
}
