// Service layer: the UI only talks to this file. For the prototype it returns
// mock data; later it can call /api/v1 (Next.js, ASP.NET Core or FastAPI)
// without touching any component.
import type { SearchResult, Workspace } from "./types";
import { mockWorkspaces } from "./mock";

export async function getWorkspace(id: string): Promise<Workspace | null> {
  return mockWorkspaces.find((w) => w.id === id) ?? null;
}

export async function listWorkspaces(): Promise<Workspace[]> {
  return mockWorkspaces;
}

// F11: finds questions and insights that match the query in any workspace.
export async function searchAcrossWorkspaces(query: string): Promise<SearchResult[]> {
  const needle = query.trim().toLowerCase();
  if (!needle) return [];

  const results: SearchResult[] = [];
  const matches = (...parts: (string | number | undefined)[]) =>
    parts.some((part) => String(part ?? "").toLowerCase().includes(needle));

  for (const ws of mockWorkspaces) {
    const base = { workspaceId: ws.id, workspaceName: ws.name };

    for (const file of ws.files) {
      for (const q of file.reviewQuestions ?? []) {
        if (matches(q.text, q.tags.topic.value, q.tags.lecturer.value, file.year, ws.name)) {
          results.push({
            ...base,
            kind: "question",
            text: q.text,
            topic: q.tags.topic.value,
            year: file.year,
            lecturer: q.tags.lecturer.value,
          });
        }
      }
    }

    for (const q of ws.practiceSet) {
      if (matches(q.prompt, q.topic, ws.name)) {
        results.push({ ...base, kind: "question", text: q.prompt, topic: q.topic });
      }
    }

    for (const p of ws.predictions) {
      if (matches(p.question, p.topic, ws.name)) {
        results.push({ ...base, kind: "insight", text: p.question, topic: p.topic });
      }
    }

    for (const row of ws.topicMap) {
      if (matches(row.topic)) {
        const total = Object.values(row.counts).reduce((sum, n) => sum + n, 0);
        results.push({
          ...base,
          kind: "insight",
          text: `${row.topic}: ${total} questions across ${ws.years.length} years`,
          topic: row.topic,
        });
      }
    }
  }

  return results;
}
