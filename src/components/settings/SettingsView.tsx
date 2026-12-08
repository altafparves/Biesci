"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import {
  deleteCurrentUser,
  errorMessage,
  exportWorkspaceZip,
  getCurrentUser,
  isOffline,
  updateUserProfile,
} from "@/lib/api";
import { PlanBadge } from "@/components/PlanBadge";
import { GUEST, useSessionKey } from "@/lib/session";
import type { UserProfile } from "@/lib/types";
import { useWorkspaceList } from "@/lib/useWorkspaceList";
import { resetWorkspaces } from "@/lib/workspaceStore";
import { createZip } from "@/lib/zip";

const ALL = "all";

const README = `# Biesci workspace export

This archive holds your Biesci workspaces in a portable format.

## Files
- README.md: this file.
- workspaces/<name>.json: one file per exported workspace.

## Schema of a workspace file
- id, name: identity of the workspace (one workspace per course).
- questionCount, lastActivity: summary shown on the Home screen.
- context: exam type, lecturer, exam date, days left and syllabus.
- files[]: uploaded exam papers (name, year, status, error reason, questions awaiting review).
- topicMap[]: questions per topic and year, split by exam type and lecturer.
- dossiers[]: lecturer testing-style profiles.
- predictions[]: ranked predicted exam questions.
- practiceSet[]: practice questions with model answers and your self-report rating.
`;

const fieldClass = "mt-1 block w-full rounded-xl border border-brand/40 bg-surface px-4 py-3 text-[15px] text-ink";

function slug(text: string) {
  return text.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "") || "workspace";
}

const EMPTY_PROFILE: UserProfile = { name: "", email: "", program: "", plan: "free" };

export function SettingsView() {
  const router = useRouter();
  const session = useSessionKey();
  const signedIn = session !== null && session !== GUEST;
  const { workspaces } = useWorkspaceList();

  const [profile, setProfile] = useState(EMPTY_PROFILE);
  const [loadedFor, setLoadedFor] = useState<string | null>(null);
  const [profileSaved, setProfileSaved] = useState(true);
  const [profileError, setProfileError] = useState<string | null>(null);
  const [exportTarget, setExportTarget] = useState(ALL);
  const [exporting, setExporting] = useState(false);
  const [exported, setExported] = useState<string | null>(null);
  const [exportError, setExportError] = useState<string | null>(null);
  const [confirmingDelete, setConfirmingDelete] = useState(false);
  const [deleting, setDeleting] = useState(false);
  const [deleteError, setDeleteError] = useState<string | null>(null);
  const profileReady = signedIn && loadedFor === session;

  useEffect(() => {
    if (session === null || session === GUEST) return;
    let cancelled = false;
    getCurrentUser().then(
      (user) => {
        if (cancelled) return;
        setProfile(user);
        setLoadedFor(session);
        setProfileSaved(true);
        setProfileError(null);
      },
      (cause) => {
        if (!cancelled) setProfileError(errorMessage(cause));
      },
    );
    return () => {
      cancelled = true;
    };
  }, [session]);

  // Escape closes the delete confirmation.
  useEffect(() => {
    if (!confirmingDelete) return;
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && setConfirmingDelete(false);
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [confirmingDelete]);

  function changeProfile(key: keyof UserProfile, value: string) {
    setProfile((current) => ({ ...current, [key]: value }));
    setProfileSaved(false);
  }

  async function saveProfile() {
    setProfileError(null);
    try {
      setProfile(await updateUserProfile(profile));
      setProfileSaved(true);
    } catch (cause) {
      setProfileError(errorMessage(cause));
    }
  }

  // F12: requests the portable ZIP from FastAPI and builds it in the browser only when offline.
  async function exportWorkspaces() {
    if (exporting) return;
    const selected = exportTarget === ALL ? workspaces : workspaces.filter((w) => w.id === exportTarget);
    setExporting(true);
    setExported(null);
    setExportError(null);
    try {
      let blob: Blob;
      try {
        blob = await exportWorkspaceZip(exportTarget);
      } catch (cause) {
        if (!isOffline(cause)) {
          setExportError(errorMessage(cause));
          return;
        }
        const entries = selected.map((w) => ({ name: `workspaces/${slug(w.name)}.json`, content: JSON.stringify(w, null, 2) }));
        blob = new Blob([createZip([{ name: "README.md", content: README }, ...entries])], { type: "application/zip" });
      }
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = exportTarget === ALL ? "biesci-export.zip" : `biesci-${slug(selected[0]?.name ?? "workspace")}.zip`;
      document.body.appendChild(link);
      link.click();
      link.remove();
      setTimeout(() => URL.revokeObjectURL(url), 1000);
      setExported(`Exported ${selected.length} ${selected.length === 1 ? "workspace" : "workspaces"}.`);
    } finally {
      setExporting(false);
    }
  }

  async function deleteAccount() {
    setDeleting(true);
    setDeleteError(null);
    try {
      await deleteCurrentUser();
      resetWorkspaces();
      router.push("/login");
    } catch (cause) {
      setDeleteError(`Your account was not deleted. ${errorMessage(cause)}`);
    } finally {
      setDeleting(false);
      setConfirmingDelete(false);
    }
  }

  return (
    <main className="mx-auto max-w-3xl px-8 pb-20 pt-4">
      <h1 className="font-serif text-[40px] leading-tight">Settings</h1>

      <section className="mt-6 rounded-[28px] bg-surface p-6 shadow-sm">
        <div className="flex items-center justify-between gap-3">
          <h2 className="text-[22px]">Profile</h2>
          {profileReady && (
            <Link href="/pricing" className="flex items-center gap-2 text-[13px] text-muted hover:text-ink">
              <PlanBadge plan={profile.plan} />
              View plans
            </Link>
          )}
        </div>
        {session === GUEST ? (
          <p className="mt-3 text-[15px] text-muted">
            <Link href="/login" className="text-brand underline">
              Log in
            </Link>{" "}
            to manage your profile.
          </p>
        ) : (
          <form
            className="mt-4"
            onSubmit={(e) => {
              e.preventDefault();
              void saveProfile();
            }}
          >
            <fieldset disabled={!profileReady} className="disabled:opacity-60">
              <label className="block text-[13px] text-muted">
                Full Name
                <input value={profile.name} onChange={(e) => changeProfile("name", e.target.value)} required className={fieldClass} />
              </label>
              <label className="mt-4 block text-[13px] text-muted">
                Email
                <input
                  type="email"
                  value={profile.email}
                  onChange={(e) => changeProfile("email", e.target.value)}
                  required
                  className={fieldClass}
                />
              </label>
              <label className="mt-4 block text-[13px] text-muted">
                Institution / Program
                <input value={profile.program} onChange={(e) => changeProfile("program", e.target.value)} className={fieldClass} />
              </label>
              <div className="mt-5 flex items-center gap-3">
                <button type="submit" className="rounded-full bg-brand px-6 py-2.5 text-[15px] text-white">
                  Save profile
                </button>
                {profileReady && (
                  <span
                    className={`rounded-full px-3 py-1 text-[11px] ${
                      profileSaved ? "bg-success-bg text-[#1f7a46]" : "bg-warn-bg text-[#8a6d00]"
                    }`}
                  >
                    {profileSaved ? "Saved" : "Unsaved"}
                  </span>
                )}
              </div>
            </fieldset>
            {profileError && (
              <p role="alert" className="mt-3 text-[13px] text-[#b3392f]">
                {profileError}
              </p>
            )}
          </form>
        )}
      </section>

      <section className="mt-6 rounded-[28px] bg-surface p-6 shadow-sm">
        <h2 className="text-[22px]">Data &amp; Privacy</h2>

        <div className="mt-4">
          <h3 className="text-[15px]">Export workspace as ZIP</h3>
          <p className="text-[13px] text-muted">
            Download your workspaces as a portable archive with a README that describes the data.
          </p>
          <div className="mt-3 flex flex-wrap items-stretch gap-3">
            <div className="relative min-w-[14rem]">
              <select
                aria-label="Workspace to export"
                value={exportTarget}
                disabled={workspaces.length === 0}
                onChange={(e) => {
                  setExportTarget(e.target.value);
                  setExported(null);
                }}
                className="h-11 w-full cursor-pointer appearance-none rounded-full border border-brand/40 bg-surface pl-5 pr-11 text-[15px] text-ink outline-none transition hover:border-brand focus-visible:border-brand focus-visible:ring-2 focus-visible:ring-brand/25 disabled:cursor-not-allowed disabled:border-line disabled:bg-skeleton disabled:text-disabled"
              >
                <option value={ALL}>All workspaces</option>
                {workspaces.map((w) => (
                  <option key={w.id} value={w.id}>
                    {w.name}
                  </option>
                ))}
              </select>
              <svg
                aria-hidden
                viewBox="0 0 20 20"
                className="pointer-events-none absolute right-4 top-1/2 h-4 w-4 -translate-y-1/2 text-brand"
                fill="none"
                stroke="currentColor"
                strokeWidth="2"
                strokeLinecap="round"
                strokeLinejoin="round"
              >
                <path d="m5 7.5 5 5 5-5" />
              </svg>
            </div>
            <button
              type="button"
              onClick={exportWorkspaces}
              disabled={workspaces.length === 0 || exporting}
              className="inline-flex h-11 items-center gap-2 rounded-full bg-brand px-6 text-[15px] text-white outline-none transition hover:bg-brand-deep focus-visible:ring-2 focus-visible:ring-brand/40 focus-visible:ring-offset-2 disabled:cursor-not-allowed disabled:bg-skeleton disabled:text-disabled disabled:hover:bg-skeleton"
            >
              {exporting && (
                <span
                  aria-hidden
                  className="inline-block h-4 w-4 animate-spin rounded-full border-2 border-white border-t-transparent"
                />
              )}
              {exporting ? "Exporting…" : "Download ZIP"}
            </button>
          </div>
          {workspaces.length === 0 && <p className="mt-2 text-[13px] text-muted">You have no workspaces to export yet.</p>}
          {exportError && (
            <p role="alert" className="mt-2 text-[13px] text-[#b3392f]">
              {exportError}
            </p>
          )}
          {exported && (
            <p role="status" className="mt-2 text-[13px] text-[#1f7a46]">
              {exported}
            </p>
          )}
        </div>

        <div className="mt-8 border-t border-line/60 pt-6">
          <h3 className="text-[15px] text-[#b3392f]">Delete account</h3>
          <p className="text-[13px] text-muted">This permanently removes your account and workspaces.</p>
          <button
            type="button"
            onClick={() => setConfirmingDelete(true)}
            disabled={!signedIn}
            className="mt-3 rounded-full bg-[#b3392f] px-6 py-2.5 text-[15px] text-white disabled:opacity-50"
          >
            Delete account
          </button>
          {deleteError && (
            <p role="alert" className="mt-3 text-[13px] text-[#b3392f]">
              {deleteError}
            </p>
          )}
        </div>
      </section>

      {confirmingDelete && (
        <div
          className="fixed inset-0 z-30 flex items-center justify-center bg-ink/40 p-4"
          onMouseDown={(e) => e.target === e.currentTarget && setConfirmingDelete(false)}
        >
          <div
            role="alertdialog"
            aria-modal="true"
            aria-labelledby="delete-title"
            className="w-full max-w-md rounded-[28px] bg-surface p-7 shadow-xl"
          >
            <h2 id="delete-title" className="font-serif text-[28px]">
              Delete your account?
            </h2>
            <p className="mt-2 text-[15px] text-muted">
              All your workspaces, uploaded papers and settings will be removed. This cannot be undone.
            </p>
            <div className="mt-6 flex justify-end gap-3">
              <button
                type="button"
                autoFocus
                onClick={() => setConfirmingDelete(false)}
                className="rounded-full border border-brand/40 px-5 py-2.5 text-[15px]"
              >
                Cancel
              </button>
              <button
                type="button"
                onClick={() => void deleteAccount()}
                disabled={deleting}
                className="rounded-full bg-[#b3392f] px-5 py-2.5 text-[15px] text-white disabled:opacity-60"
              >
                Delete account
              </button>
            </div>
          </div>
        </div>
      )}
    </main>
  );
}
