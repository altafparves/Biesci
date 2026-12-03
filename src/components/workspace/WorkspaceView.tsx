"use client";

import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import { regenerateInsight } from "@/lib/api";
import type { Workspace } from "@/lib/types";
import { AccountMenu } from "@/components/AccountMenu";
import { SourcesPanel } from "./SourcesPanel";
import { TopicMap } from "./TopicMap";
import { LecturerDossier } from "./LecturerDossier";
import { ExamPrediction } from "./ExamPrediction";
import { EmptyWorkspaceState } from "./EmptyWorkspaceState";
import { InsightsSkeleton } from "./Loading";
import { PracticeSet } from "./PracticeSet";
import { StudioPanel } from "./StudioPanel";

const POLL_MS = 2500;
const MAX_POLLS = 240; // gives up after about ten minutes
const AUTO_INSIGHTS = ["topic-map", "lecturer-dossier", "exam-prediction"];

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

  const [uploading, setUploading] = useState(0); // files whose upload request is still in flight
  const [autoGenerating, setAutoGenerating] = useState(false);
  const processing = workspace.files.filter((f) => f.status === "processing").length;
  const reading = uploading > 0 || processing > 0;
  const working = reading || autoGenerating; // generators and exam-context saving wait for this

  // The server reads files in the background, so follow it until every file has a final status.
  useEffect(() => {
    if (offline || processing === 0) return;
    let polls = 0;
    const timer = window.setInterval(() => {
      polls += 1;
      if (polls > MAX_POLLS) window.clearInterval(timer);
      else void onRefresh().catch(() => {}); // a failed poll is retried on the next tick
    }, POLL_MS);
    return () => window.clearInterval(timer);
  }, [offline, processing, onRefresh]);

  // When reading finishes, build the insights so the center panel is not left empty.
  // Plan locks answer with "upgrade required"; that is expected here, so it stays silent.
  const wasReading = useRef(false);
  const readable = workspace.files.some((f) => f.status === "done" || f.status === "needs_review");
  useEffect(() => {
    const finished = wasReading.current && !reading;
    wasReading.current = reading;
    if (!finished || offline || !readable) return;
    void (async () => {
      setAutoGenerating(true);
      for (const key of AUTO_INSIGHTS) {
        try {
          await regenerateInsight(workspace.id, key, { quiet: true });
        } catch {
          // Locked by the plan or a transient failure: the Studio buttons stay available.
        }
      }
      try {
        await onRefresh();
      } catch {
        // The next refresh will show the new insights.
      }
      setAutoGenerating(false);
    })();
  }, [reading, readable, offline, workspace.id, onRefresh]);

  const centerLoading = !hasInsights && working;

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
        <SourcesPanel ws={workspace} onRefresh={onRefresh} onUploadingChange={setUploading} locked={working} />
        <div className="space-y-6">
          {centerLoading ? (
            <InsightsSkeleton
              message={reading ? "Reading your papers. Insights appear here next…" : "Generating insights…"}
            />
          ) : !hasInsights ? (
            <EmptyWorkspaceState hasFiles={workspace.files.length > 0} />
          ) : (
            <>
              {autoGenerating && (
                <p role="status" className="text-[13px] text-muted">
                  Updating insights…
                </p>
              )}
              {workspace.topicMap.length > 0 && <TopicMap ws={workspace} />}
              <LecturerDossier dossiers={workspace.dossiers} />
              <ExamPrediction ws={workspace} />
              <PracticeSet questions={workspace.practiceSet} workspaceId={workspace.id} />
            </>
          )}
        </div>
        <StudioPanel ws={workspace} onRefresh={onRefresh} locked={working} />
      </div>
    </main>
  );
}
