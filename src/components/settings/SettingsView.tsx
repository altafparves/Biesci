"use client";

import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { exportWorkspaceZip, updateUserProfile } from "@/lib/api";
import type { Workspace } from "@/lib/types";
import { resetWorkspaces, useWorkspaces } from "@/lib/workspaceStore";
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

export function SettingsView({ initialWorkspaces }: { initialWorkspaces: Workspace[] }) {
  const router = useRouter();
  const { workspaces } = useWorkspaces(initialWorkspaces);

  const [profile, setProfile] = useState({ name: "Deva Zukananda", email: "deva@example.com", program: "DTETI UGM" });
  const [profileSaved, setProfileSaved] = useState(true);
  const [exportTarget, setExportTarget] = useState(ALL);
  const [exported, setExported] = useState<string | null>(null);
  const [confirmingDelete, setConfirmingDelete] = useState(false);

  // Escape closes the delete confirmation.
  useEffect(() => {
    if (!confirmingDelete) return;
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && setConfirmingDelete(false);
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [confirmingDelete]);

  function changeProfile(key: keyof typeof profile, value: string) {
    setProfile((current) => ({ ...current, [key]: value }));
    setProfileSaved(false);
  }

  // F12: requests portable ZIP from FastAPI and falls back to client-side ZIP when offline.
  async function exportWorkspaces() {
    const selected = exportTarget === ALL ? workspaces : workspaces.filter((w) => w.id === exportTarget);
    const remoteBlob = await exportWorkspaceZip(exportTarget);
    const blob =
      remoteBlob ??
      new Blob(
        [
          createZip([
            { name: "README.md", content: README },
            ...selected.map((w) => ({ name: `workspaces/${slug(w.name)}.json`, content: JSON.stringify(w, null, 2) })),
          ]),
        ],
        { type: "application/zip" },
      );
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = exportTarget === ALL ? "biesci-export.zip" : `biesci-${slug(selected[0]?.name ?? "workspace")}.zip`;
    link.click();
    URL.revokeObjectURL(url);
    setExported(`Exported ${selected.length} ${selected.length === 1 ? "workspace" : "workspaces"}.`);
  }

  function deleteAccount() {
    resetWorkspaces(); // the prototype has no server, so deleting the account clears what this browser stored
    router.push("/login");
  }

  return (
    <main className="mx-auto max-w-3xl px-8 pb-20 pt-4">
      <h1 className="font-serif text-[40px] leading-tight">Settings</h1>

      <section className="mt-6 rounded-[28px] bg-surface p-6 shadow-sm">
        <h2 className="text-[22px]">Profile</h2>
        <form
          className="mt-4"
          onSubmit={async (e) => {
            e.preventDefault();
            await updateUserProfile(profile);
            setProfileSaved(true);
          }}
        >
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
            <span
              className={`rounded-full px-3 py-1 text-[11px] ${
                profileSaved ? "bg-success-bg text-[#1f7a46]" : "bg-warn-bg text-[#8a6d00]"
              }`}
            >
              {profileSaved ? "Saved" : "Unsaved"}
            </span>
          </div>
        </form>
      </section>

      <section className="mt-6 rounded-[28px] bg-surface p-6 shadow-sm">
        <h2 className="text-[22px]">Data &amp; Privacy</h2>

        <div className="mt-4">
          <h3 className="text-[15px]">Export workspace as ZIP</h3>
          <p className="text-[13px] text-muted">
            Download your workspaces as a portable archive with a README that describes the data.
          </p>
          <div className="mt-3 flex flex-wrap items-center gap-3">
            <select
              aria-label="Workspace to export"
              value={exportTarget}
              onChange={(e) => {
                setExportTarget(e.target.value);
                setExported(null);
              }}
              className="rounded-full border border-brand/40 bg-surface px-4 py-2.5 text-[15px]"
            >
              <option value={ALL}>All workspaces</option>
              {workspaces.map((w) => (
                <option key={w.id} value={w.id}>
                  {w.name}
                </option>
              ))}
            </select>
            <button
              type="button"
              onClick={exportWorkspaces}
              disabled={workspaces.length === 0}
              className="rounded-full bg-brand px-6 py-2.5 text-[15px] text-white disabled:opacity-50"
            >
              Download ZIP
            </button>
            {exported && (
              <span role="status" className="text-[13px] text-[#1f7a46]">
                {exported}
              </span>
            )}
          </div>
        </div>

        <div className="mt-8 border-t border-line/60 pt-6">
          <h3 className="text-[15px] text-[#b3392f]">Delete account</h3>
          <p className="text-[13px] text-muted">This permanently removes your account and workspaces.</p>
          <button
            type="button"
            onClick={() => setConfirmingDelete(true)}
            className="mt-3 rounded-full bg-[#b3392f] px-6 py-2.5 text-[15px] text-white"
          >
            Delete account
          </button>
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
              <button type="button" onClick={deleteAccount} className="rounded-full bg-[#b3392f] px-5 py-2.5 text-[15px] text-white">
                Delete account
              </button>
            </div>
          </div>
        </div>
      )}
    </main>
  );
}
