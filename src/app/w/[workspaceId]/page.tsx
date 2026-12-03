import { Suspense } from "react";
import { WorkspaceLoader, WorkspaceLoading } from "@/components/workspace/WorkspaceLoader";

type Params = Promise<{ workspaceId: string }>;

export default function WorkspacePage({ params }: { params: Params }) {
  return (
    <Suspense fallback={<WorkspaceLoading />}>
      <Workspace params={params} />
    </Suspense>
  );
}

// Reading params is request data, so it happens inside the Suspense boundary above.
async function Workspace({ params }: { params: Params }) {
  const { workspaceId } = await params;
  return <WorkspaceLoader key={workspaceId} id={workspaceId} />;
}
