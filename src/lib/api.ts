// Service layer: the UI only talks to this file. For the prototype it returns
// mock data; later it can call /api/v1 (Next.js, ASP.NET Core or FastAPI)
// without touching any component.
import type { Workspace } from "./types";
import { mockWorkspaces } from "./mock";

export async function getWorkspace(id: string): Promise<Workspace | null> {
  return mockWorkspaces.find((w) => w.id === id) ?? null;
}

export async function listWorkspaces(): Promise<Workspace[]> {
  return mockWorkspaces;
}
