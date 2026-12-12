// Service layer: the UI only talks to this file. Calls FastAPI at NEXT_PUBLIC_API_URL
// (default http://localhost:8000/api/v1). Failed requests throw; callers decide whether an
// unreachable backend may fall back to the data saved in the browser.
import type {
  ExamContext,
  ExamFile,
  ExtractedQuestion,
  PracticeQuestion,
  SearchResult,
  SelfReportRating,
  UserProfile,
  Workspace,
} from "./types";
import { mockWorkspaces } from "./mock";
import { clearSession, getAuthToken, getRefreshToken, setSession } from "./session";

const API_BASE = (
  process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1"
).replace(/\/+$/, "");

const DEFAULT_TIMEOUT_MS = 15_000;
// OCR, classification and generation call language models, with up to 35s per call plus failover.
const AI_TIMEOUT_MS = 120_000;
const UPLOAD_TIMEOUT_MS = 300_000;

// The plan does not allow the action (HTTP 402 with code "upgrade_required").
export interface UpgradeInfo {
  feature: string;
  requiredPlan: string;
  message: string;
}

export const UPGRADE_EVENT = "biesci:upgrade-required";

// The server answered with an error status.
export class ApiError extends Error {
  constructor(
    readonly status: number,
    message: string,
    readonly upgrade?: UpgradeInfo,
  ) {
    super(message);
    this.name = "ApiError";
  }
}

function isTimeout(error: unknown) {
  return error instanceof Error && error.name === "TimeoutError";
}

// True when no answer arrived at all.
export function isOffline(error: unknown) {
  return !(error instanceof ApiError);
}

export function errorMessage(error: unknown): string {
  if (error instanceof ApiError) return error.message;
  if (isTimeout(error)) return "The server took too long to answer. It may still be working, so reload in a minute.";
  return "Cannot reach the server. Check your connection and try again.";
}

async function readError(res: Response, quiet = false): Promise<ApiError> {
  let message = `Request failed (${res.status}).`;
  let upgrade: UpgradeInfo | undefined;
  try {
    const body: { detail?: unknown } = await res.json();
    const detail = body.detail as Partial<UpgradeInfo> & { code?: string };
    if (typeof body.detail === "string") message = body.detail;
    else if (detail && typeof detail === "object" && detail.code === "upgrade_required") {
      upgrade = {
        feature: String(detail.feature ?? ""),
        requiredPlan: String(detail.requiredPlan ?? ""),
        message: String(detail.message ?? "Upgrade your plan to use this feature."),
      };
      message = upgrade.message;
    } else if (res.status === 422) message = "Please check the values you entered.";
  } catch {
    // The body was not JSON; keep the generic message.
  }
  if (upgrade && !quiet && typeof window !== "undefined") {
    window.dispatchEvent(new CustomEvent<UpgradeInfo>(UPGRADE_EVENT, { detail: upgrade }));
  }
  return new ApiError(res.status, message, upgrade);
}

interface AuthTokens {
  accessToken: string;
  refreshToken?: string;
}

let refreshing: Promise<boolean> | null = null;

// Access tokens last an hour. Concurrent requests share one renewal.
function renewSession(): Promise<boolean> {
  refreshing ??= (async () => {
    const refreshToken = getRefreshToken();
    if (refreshToken) {
      const res = await fetch(`${API_BASE}/auth/refresh`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ refreshToken }),
        signal: AbortSignal.timeout(DEFAULT_TIMEOUT_MS),
      });
      if (res.ok) {
        const tokens: AuthTokens = await res.json();
        setSession(tokens.accessToken, tokens.refreshToken ?? refreshToken);
        return true;
      }
      if (res.status !== 401) throw await readError(res);
    }
    clearSession();
    return false;
  })().finally(() => {
    refreshing = null;
  });
  return refreshing;
}

// `quiet` keeps a plan-limit answer from opening the upgrade toast (used by background work).
async function apiRequest(
  path: string,
  options: RequestInit = {},
  timeoutMs = DEFAULT_TIMEOUT_MS,
  quiet = false,
): Promise<Response> {
  const send = () => {
    const headers = new Headers(options.headers);
    const token = getAuthToken();
    if (token) headers.set("Authorization", `Bearer ${token}`);
    if (options.body && !(options.body instanceof FormData) && !headers.has("Content-Type")) {
      headers.set("Content-Type", "application/json");
    }
    return fetch(`${API_BASE}${path}`, {
      ...options,
      headers,
      signal: AbortSignal.timeout(timeoutMs),
      cache: "no-store",
    });
  };

  let res = await send();
  if (res.status === 401 && getAuthToken() && !path.startsWith("/auth/")) {
    if (!(await renewSession())) throw new ApiError(401, "Your session has expired. Please log in again.");
    res = await send();
  }
  if (!res.ok) throw await readError(res, quiet);
  return res;
}

async function apiFetch<T>(path: string, options: RequestInit = {}, timeoutMs?: number, quiet = false): Promise<T> {
  const res = await apiRequest(path, options, timeoutMs, quiet);
  if (res.status === 204) return undefined as T;
  return (await res.json()) as T;
}

const workspacePath = (id: string) => `/workspaces/${encodeURIComponent(id)}`;

export function listWorkspaces(): Promise<Workspace[]> {
  return apiFetch("/workspaces");
}

export function getWorkspace(id: string): Promise<Workspace> {
  return apiFetch(workspacePath(id));
}

export function createWorkspaceRemote(name: string): Promise<Workspace> {
  return apiFetch("/workspaces", { method: "POST", body: JSON.stringify({ name, fileNames: [] }) });
}

export function renameWorkspaceRemote(id: string, name: string): Promise<Workspace> {
  return apiFetch(workspacePath(id), { method: "PATCH", body: JSON.stringify({ name }) });
}

export function deleteWorkspaceRemote(id: string): Promise<void> {
  return apiFetch(workspacePath(id), { method: "DELETE" });
}

// The server answers as soon as the files are saved; each file starts as "processing".
export interface UploadResult {
  jobId: string;
  uploadedCount: number;
  processingCount?: number;
  succeededCount: number;
  failedCount: number;
  files: ExamFile[];
}

export function uploadSourceFiles(workspaceId: string, files: File[]): Promise<UploadResult> {
  const form = new FormData();
  for (const file of files) form.append("files", file);
  return apiFetch(`${workspacePath(workspaceId)}/sources`, { method: "POST", body: form }, UPLOAD_TIMEOUT_MS);
}

export function updateQuestionTags(
  workspaceId: string,
  questionId: string,
  tags: Record<string, string>,
): Promise<ExtractedQuestion> {
  return apiFetch(
    `${workspacePath(workspaceId)}/questions/${encodeURIComponent(questionId)}/tags`,
    { method: "PATCH", body: JSON.stringify(tags) },
    AI_TIMEOUT_MS,
  );
}

export function confirmQuestionTags(workspaceId: string, questionId: string): Promise<ExtractedQuestion> {
  return apiFetch(
    `${workspacePath(workspaceId)}/questions/${encodeURIComponent(questionId)}/tags/confirm`,
    { method: "POST" },
    AI_TIMEOUT_MS,
  );
}

export function saveExamContext(workspaceId: string, context: Partial<ExamContext>): Promise<ExamContext> {
  return apiFetch(
    `${workspacePath(workspaceId)}/exam-context`,
    {
      method: "PUT",
      body: JSON.stringify({
        examType: context.examType ?? "Final",
        lecturer: context.lecturer ?? "",
        date: context.date ?? "",
        syllabus: context.syllabus ?? null,
      }),
    },
    AI_TIMEOUT_MS,
  );
}

export function regenerateInsight(
  workspaceId: string,
  toolKey: string,
  options: { quiet?: boolean } = {},
): Promise<{ type: string; updatedCount: number; workspaceId: string }> {
  return apiFetch(
    `${workspacePath(workspaceId)}/insights/${encodeURIComponent(toolKey)}/regenerate`,
    { method: "POST" },
    AI_TIMEOUT_MS,
    options.quiet,
  );
}

export function generatePracticeSet(
  workspaceId: string,
  count: number,
  topics: string[],
): Promise<{ id: string; items: PracticeQuestion[] }> {
  return apiFetch(
    `${workspacePath(workspaceId)}/practice-sets`,
    { method: "POST", body: JSON.stringify({ count, topics }) },
    AI_TIMEOUT_MS,
  );
}

export function ratePracticeItem(
  workspaceId: string,
  itemId: string,
  rating: SelfReportRating,
): Promise<{ item: PracticeQuestion; ratedCount: number; totalCount: number }> {
  return apiFetch(`${workspacePath(workspaceId)}/practice-sets/items/${encodeURIComponent(itemId)}/rating`, {
    method: "PUT",
    body: JSON.stringify({ rating }),
  });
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
    // The query is embedded by a language model, so allow more than the default.
    return await apiFetch<SearchResult[]>(`/search?${params.toString()}`, {}, 40_000);
  } catch (error) {
    // Sample results only stand in for an unreachable server. A refused or failed request is
    // reported to the caller so the UI can say the search failed instead of "no matches".
    if (isOffline(error)) return fallbackSearchMock(query);
    throw error;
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

async function authenticate(path: string, body: object): Promise<void> {
  const tokens = await apiFetch<AuthTokens>(path, { method: "POST", body: JSON.stringify(body) });
  setSession(tokens.accessToken, tokens.refreshToken ?? null);
}

export function loginUser(email: string, password: string): Promise<void> {
  return authenticate("/auth/login", { email, password });
}

export function registerUser(email: string, password: string): Promise<void> {
  return authenticate("/auth/register", { email, password, fullName: email.split("@")[0] });
}

// Forgets the session at once; telling the server to revoke the token is best effort.
export function logoutUser(): void {
  if (getAuthToken()) void apiRequest("/auth/logout", { method: "POST" }).catch(() => {});
  clearSession();
}

interface ProfileResponse {
  fullName: string;
  email: string;
  institution: string;
  plan?: string;
}

const toProfile = (p: ProfileResponse): UserProfile => ({
  name: p.fullName,
  email: p.email,
  program: p.institution,
  plan: p.plan ?? "free",
});

export async function getCurrentUser(): Promise<UserProfile> {
  return toProfile(await apiFetch<ProfileResponse>("/users/me"));
}

export async function updateUserProfile(profile: UserProfile): Promise<UserProfile> {
  return toProfile(
    await apiFetch<ProfileResponse>("/users/me", {
      method: "PATCH",
      body: JSON.stringify({ fullName: profile.name, email: profile.email, institution: profile.program }),
    }),
  );
}

export async function deleteCurrentUser(): Promise<void> {
  await apiFetch<void>("/users/me", { method: "DELETE" });
  clearSession();
}

export async function exportWorkspaceZip(workspaceId: string): Promise<Blob> {
  const res = await apiRequest(`${workspacePath(workspaceId)}/export/download`, {}, AI_TIMEOUT_MS);
  return res.blob();
}
