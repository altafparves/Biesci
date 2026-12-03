// Files picked in the "New workspace" dialog cannot travel through the URL, so they wait here
// (in memory, same tab) while the browser moves to the new workspace, which then uploads them.
const pending = new Map<string, File[]>();

export function stashPendingUpload(workspaceId: string, files: File[]) {
  if (files.length > 0) pending.set(workspaceId, files);
}

export function takePendingUpload(workspaceId: string): File[] {
  const files = pending.get(workspaceId) ?? [];
  pending.delete(workspaceId);
  return files;
}
