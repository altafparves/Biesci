import Link from "next/link";
import { notFound } from "next/navigation";
import { getWorkspace, listWorkspaces } from "@/lib/api";
import { SourcesPanel } from "@/components/workspace/SourcesPanel";
import { TopicMap } from "@/components/workspace/TopicMap";
import { LecturerDossier } from "@/components/workspace/LecturerDossier";
import { ExamPrediction } from "@/components/workspace/ExamPrediction";
import { EmptyWorkspaceState } from "@/components/workspace/EmptyWorkspaceState";
import { PracticeSet } from "@/components/workspace/PracticeSet";
import { StudioPanel } from "@/components/workspace/StudioPanel";

// Prototype: workspaces come from mock data, so prerender them at build time.
export async function generateStaticParams() {
  return (await listWorkspaces()).map((w) => ({ workspaceId: w.id }));
}

export default async function WorkspacePage({
  params,
}: {
  params: Promise<{ workspaceId: string }>;
}) {
  const { workspaceId } = await params;
  const ws = await getWorkspace(workspaceId);
  if (!ws) notFound();

  return (
    <main className="min-h-screen px-8 py-10">
      <header className="mb-8 flex items-center gap-5">
        <Link href="/" className="rounded-full bg-surface px-5 py-2.5 text-[15px] shadow-sm">
          ← Home
        </Link>
        <h1 className="font-serif text-[28px]">{ws.name}</h1>
        <div className="ml-auto flex h-11 w-11 items-center justify-center rounded-full bg-line text-sm">AP</div>
      </header>
      <div className="grid items-start gap-6 lg:grid-cols-[320px_1fr_320px]">
        <SourcesPanel ws={ws} />
        <div className="space-y-6">
          {ws.files.length === 0 ? (
            <EmptyWorkspaceState />
          ) : (
            <>
              {ws.topicMap.length > 0 && <TopicMap ws={ws} />}
              <LecturerDossier dossiers={ws.dossiers} />
              <ExamPrediction ws={ws} />
              <PracticeSet questions={ws.practiceSet} />
            </>
          )}
        </div>
        <StudioPanel ws={ws} />
      </div>
    </main>
  );
}
