"use client";

// Browser-side store for the Home screen: workspaces the user created, renamed or deleted.
// The prototype has no backend, so the list lives in localStorage; until the user changes
// something, the mock workspaces passed in by the page are used as they are.
import { useCallback, useMemo, useSyncExternalStore } from "react";
import type { ExamFile, Workspace } from "./types";

const STORAGE_KEY = "biesci:workspaces:v1";
const CHANGE_EVENT = "biesci:workspaces-changed";
const ACCEPTED_EXTENSIONS = [".pdf", ".jpg", ".jpeg", ".png", ".heic"];
const EXAM_WORDS = /^(final|midterm|quiz|exam|uts|uas)$/i;

function subscribe(onChange: () => void) {
  window.addEventListener("storage", onChange);
  window.addEventListener(CHANGE_EVENT, onChange);
  return () => {
    window.removeEventListener("storage", onChange);
    window.removeEventListener(CHANGE_EVENT, onChange);
  };
}

// The raw string is the snapshot, so React only re-renders when the stored text really changes.
function readRaw(): string | null {
  try {
    return window.localStorage.getItem(STORAGE_KEY);
  } catch {
    return null; // storage can be blocked (private window); fall back to the mock data
  }
}

function parse(raw: string | null): Workspace[] | null {
  if (!raw) return null;
  try {
    const value: unknown = JSON.parse(raw);
    return Array.isArray(value) ? (value as Workspace[]) : null;
  } catch {
    return null;
  }
}

export function saveWorkspaces(list: Workspace[]) {
  try {
    window.localStorage.setItem(STORAGE_KEY, JSON.stringify(list));
  } catch {
    // Not persisted; the change is lost on reload but the app keeps working.
  }
  window.dispatchEvent(new Event(CHANGE_EVENT));
}

// Forgets every change and goes back to the mock workspaces (used when the account is deleted).
export function resetWorkspaces() {
  try {
    window.localStorage.removeItem(STORAGE_KEY);
  } catch {
    // Nothing stored that we could remove.
  }
  window.dispatchEvent(new Event(CHANGE_EVENT));
}

// The workspaces to show: the stored list if the user changed anything, otherwise `initial`.
export function useWorkspaces(initial: Workspace[]) {
  const raw = useSyncExternalStore(subscribe, readRaw, () => null);
  const workspaces = useMemo(() => parse(raw) ?? initial, [raw, initial]);

  const update = useCallback(
    (change: (current: Workspace[]) => Workspace[]) => saveWorkspaces(change(workspaces)),
    [workspaces],
  );
  return { workspaces, update };
}

export function isAcceptedFile(name: string) {
  const lower = name.toLowerCase();
  return ACCEPTED_EXTENSIONS.some((ext) => lower.endsWith(ext));
}

// US1 AC1: guess the course name from a file name, e.g. "Algorithms_Final_2024.pdf" -> "Algorithms".
export function courseNameFromFile(fileName: string): string {
  const base = fileName.replace(/\.[^.]+$/, "");
  const words = base.split(/[_\-\s.]+/).filter(Boolean);
  const course = words.filter((w) => !EXAM_WORDS.test(w) && !/^\d{2,4}$/.test(w)).join(" ");
  return course || words.join(" ") || base;
}

export function createWorkspace(name: string, fileNames: string[]): Workspace {
  const slug = name.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "") || "workspace";
  const year = new Date().getFullYear();
  const files: ExamFile[] = fileNames.map((fileName, i) => ({
    id: `new-${i}`,
    name: fileName,
    year,
    meta: "Uploaded just now",
    status: "done",
  }));

  return {
    id: `${slug}-${crypto.randomUUID().slice(0, 8)}`,
    name,
    questionCount: 0,
    lastActivity: "Just now",
    fileCount: files.length,
    ready: files.length,
    needsReview: 0,
    failed: 0,
    context: { examType: "Final", lecturer: "", date: "", daysLeft: 0 },
    files,
    years: files.length > 0 ? [year] : [],
    topicMap: [],
    dossiers: [],
    predictions: [],
    practiceSet: [],
  };
}
