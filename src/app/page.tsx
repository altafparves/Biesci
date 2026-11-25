import { listWorkspaces } from "@/lib/api";
import { TopNavbar } from "@/components/home/TopNavbar";
import { WorkspaceGrid } from "@/components/home/WorkspaceGrid";

export default async function Home() {
  const workspaces = await listWorkspaces();
  return (
    <div className="min-h-screen">
      <TopNavbar />
      <WorkspaceGrid initial={workspaces} />
    </div>
  );
}
