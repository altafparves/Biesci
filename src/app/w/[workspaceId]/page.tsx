import { getWorkspace, listWorkspaces } from "@/lib/api";
import { LocalWorkspace, WorkspaceView } from "@/components/workspace/WorkspaceView";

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

  // Not a mock workspace: it may have been created on the Home screen and saved in the browser.
  if (!ws) return <LocalWorkspace id={workspaceId} />;
  return <WorkspaceView ws={ws} />;
}
