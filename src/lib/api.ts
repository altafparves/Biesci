// Service layer: the UI only talks to this file. Calls FastAPI at NEXT_PUBLIC_API_URL
// (default http://localhost:8000/api/v1) and falls back cleanly to mockWorkspaces
// when the backend is unreachable (including during Next.js static prerendering).
import type {
  ExamContext,
  ExamFile,
  ExtractedQuestion,
  PracticeQuestion,
  SearchResult,
  SelfReportRating,
  Workspace,
} from "./types";
import { mockWorkspaces } from "./mock";

const API_BASE = (
  process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1"
).replace(/\/+$/, "");

const TOKEN_KEY = "biesci.authToken";

export function getAuthToken(): string | null {
  if (typeof window === "undefined") return null;
  try {
    return window.localStorage.getItem(TOKEN_KEY);
  } catch {
    return null;
  }
}

export function setAuthToken(token: string | null): void {
  if (typeof window === "undefined") return;
  try {
    if (token) window.localStorage.setItem(TOKEN_KEY, token);
    else window.localStorage.removeItem(TOKEN_KEY);
  } catch {
    // ignore storage quota errors
  }
}

async function apiFetch<T>(
  path: string,
  options: RequestInit = {},
): Promise<T> {
  const headers = new Headers(options.headers);
  const token = getAuthToken();
  if (token && !headers.has("Authorization")) {
    headers.set("Authorization", `Bearer ${token}`);
  }
  if (
    options.body &&
    !(options.body instanceof FormData) &&
    !headers.has("Content-Type")
  ) {
    headers.set("Content-Type", "application/json");
  }

  const res = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
    signal: options.signal ?? AbortSignal.timeout(4000),
    cache: "no-store",
  });

  if (!res.ok) {
    throw new Error(`API ${res.status}: ${res.statusText}`);
  }
  if (res.status === 204) {
    return undefined as T;
  }
  return (await res.json()) as T;
}

export async function listWorkspaces(): Promise<Workspace[]> {
  if (typeof window === "undefined") {
    return mockWorkspaces;
  }
  try {
    return await apiFetch<Workspace[]>("/workspaces");
  } catch {
    return mockWorkspaces;
  }
}

export async function getWorkspace(id: string): Promise<Workspace | null> {
  if (typeof window === "undefined") {
    return mockWorkspaces.find((w) => w.id === id) ?? null;
  }
  try {
    return await apiFetch<Workspace>(`/workspaces/${encodeURIComponent(id)}`);
  } catch {
    return mockWorkspaces.find((w) => w.id === id) ?? null;
  }
}

export async function createWorkspaceRemote(
  name: string,
  fileNames: string[] = [],
): Promise<Workspace | null> {
  try {
    return await apiFetch<Workspace>("/workspaces", {
      method: "POST",
      body: JSON.stringify({ name, fileNames }),
    });
  } catch {
    return null;
  }
}

export async function renameWorkspaceRemote(
  id: string,
  name: string,
): Promise<Workspace | null> {
  try {
    return await apiFetch<Workspace>(`/workspaces/${encodeURIComponent(id)}`, {
      method: "PATCH",
      body: JSON.stringify({ name }),
    });
  } catch {
    return null;
  }
}

export async function deleteWorkspaceRemote(id: string): Promise<boolean> {
  try {
    await apiFetch<void>(`/workspaces/${encodeURIComponent(id)}`, {
      method: "DELETE",
    });
    return true;
  } catch {
    return false;
  }
}

export async function uploadSourceFiles(
  workspaceId: string,
  files: File[],
): Promise<ExamFile[] | null> {
  try {
    const form = new FormData();
    for (const file of files) {
      form.append("files", file);
    }
    return await apiFetch<ExamFile[]>(
      `/workspaces/${encodeURIComponent(workspaceId)}/sources`,
      {
        method: "POST",
        body: form,
        signal: AbortSignal.timeout(15000),
      },
    );
  } catch {
    return null;
  }
}

export async function updateQuestionTags(
  workspaceId: string,
  questionId: string,
  tags: Record<string, string>,
): Promise<ExtractedQuestion | null> {
  try {
    return await apiFetch<ExtractedQuestion>(
      `/workspaces/${encodeURIComponent(workspaceId)}/questions/${encodeURIComponent(questionId)}/tags`,
      {
        method: "PATCH",
        body: JSON.stringify(tags),
      },
    );
  } catch {
    return null;
  }
}

export async function confirmQuestionTags(
  workspaceId: string,
  questionId: string,
): Promise<ExtractedQuestion | null> {
  try {
    return await apiFetch<ExtractedQuestion>(
      `/workspaces/${encodeURIComponent(workspaceId)}/questions/${encodeURIComponent(questionId)}/tags/confirm`,
      { method: "POST" },
    );
  } catch {
    return null;
  }
}

export async function saveExamContext(
  workspaceId: string,
  context: Partial<ExamContext>,
): Promise<ExamContext | null> {
  try {
    return await apiFetch<ExamContext>(
      `/workspaces/${encodeURIComponent(workspaceId)}/exam-context`,
      {
        method: "PUT",
        body: JSON.stringify({
          examType: context.examType ?? "Final",
          lecturer: context.lecturer ?? "",
          date: context.date ?? "",
          syllabus: context.syllabus ?? null,
        }),
      },
    );
  } catch {
    return null;
  }
}

export async function regenerateInsight(
  workspaceId: string,
  toolKey: string,
): Promise<{ type: string; updatedCount: number; workspaceId: string } | null> {
  try {
    return await apiFetch(
      `/workspaces/${encodeURIComponent(workspaceId)}/insights/${encodeURIComponent(toolKey)}/regenerate`,
      { method: "POST" },
    );
  } catch {
    return null;
  }
}

export async function generatePracticeSet(
  workspaceId: string,
  count: number,
  topics: string[],
): Promise<{ id: string; items: PracticeQuestion[] } | null> {
  try {
    return await apiFetch(
      `/workspaces/${encodeURIComponent(workspaceId)}/practice-sets`,
      {
        method: "POST",
        body: JSON.stringify({ count, topics }),
        signal: AbortSignal.timeout(15000),
      },
    );
  } catch {
    return null;
  }
}

export async function ratePracticeItem(
  workspaceId: string,
  itemId: string,
  rating: SelfReportRating,
): Promise<{ item: PracticeQuestion; ratedCount: number; totalCount: number } | null> {
  try {
    return await apiFetch(
      `/workspaces/${encodeURIComponent(workspaceId)}/practice-sets/items/${encodeURIComponent(itemId)}/rating`,
      {
        method: "PUT",
        body: JSON.stringify({ rating }),
      },
    );
  } catch {
    return null;
  }
}

export interface SearchFilters {
  workspace?: string;
  course?: string;
  topic?: string;
  year?: number;
  lecturer?: string;
}

// F11: finds questions and insights that match the query in any workspace.
export async function searchAcrossWorkspaces(
  query: string,
  filters?: SearchFilters,
): Promise<SearchResult[]> {
  const params = new URLSearchParams();
  if (query.trim()) params.set("q", query.trim());
  if (filters?.workspace) params.set("workspace", filters.workspace);
  if (filters?.course) params.set("course", filters.course);
  if (filters?.topic) params.set("topic", filters.topic);
  if (filters?.year !== undefined) params.set("year", String(filters.year));
  if (filters?.lecturer) params.set("lecturer", filters.lecturer);

  if (Array.from(params.keys()).length === 0) return [];

  try {
    return await apiFetch<SearchResult[]>(`/search?${params.toString()}`);
  } catch {
    return fallbackSearchMock(query);
  }
}

function fallbackSearchMock(query: string): SearchResult[] {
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

export async function loginUser(
  email: string,
  password: string,
): Promise<boolean> {
  try {
    const res = await apiFetch<{ accessToken: string }>("/auth/login", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    });
    if (res.accessToken) {
      setAuthToken(res.accessToken);
      return true;
    }
    return false;
  } catch {
    return false;
  }
}

export async function registerUser(
  email: string,
  password: string,
  fullName?: string,
): Promise<boolean> {
  try {
    const res = await apiFetch<{ accessToken: string }>("/auth/register", {
      method: "POST",
      body: JSON.stringify({
        email,
        password,
        fullName: fullName || email.split("@")[0],
      }),
    });
    if (res.accessToken) {
      setAuthToken(res.accessToken);
      return true;
    }
    return false;
  } catch {
    return false;
  }
}

export async function updateUserProfile(profile: {
  name?: string;
  email?: string;
  program?: string;
}): Promise<boolean> {
  try {
    await apiFetch("/users/me", {
      method: "PATCH",
      body: JSON.stringify({
        fullName: profile.name,
        email: profile.email,
        institution: profile.program,
      }),
    });
    return true;
  } catch {
    return false;
  }
}

export async function exportWorkspaceZip(
  workspaceId: string,
): Promise<Blob | null> {
  try {
    const headers = new Headers();
    const token = getAuthToken();
    if (token) headers.set("Authorization", `Bearer ${token}`);
    const res = await fetch(
      `${API_BASE}/workspaces/${encodeURIComponent(workspaceId)}/export/download`,
      { headers, signal: AbortSignal.timeout(10000), cache: "no-store" },
    );
    if (!res.ok) return null;
    return await res.blob();
  } catch {
    return null;
  }
}
