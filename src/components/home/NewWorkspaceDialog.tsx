"use client";

import { useEffect, useRef, useState } from "react";
import { courseNameFromFile, isAcceptedFile } from "@/lib/workspaceStore";

const DEFAULT_NAME = "Untitled";

export function NewWorkspaceDialog({
  busy,
  error,
  onClose,
  onCreate,
}: {
  busy: boolean;
  error: string | null;
  onClose: () => void;
  onCreate: (name: string, files: File[]) => void;
}) {
  const [name, setName] = useState(DEFAULT_NAME);
  const [titleTouched, setTitleTouched] = useState(false);
  const [files, setFiles] = useState<File[]>([]);
  const [dragging, setDragging] = useState(false);
  const fileInput = useRef<HTMLInputElement>(null);

  // Escape closes the dialog.
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && onClose();
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [onClose]);

  // US1 AC1: the first file fills in the course name while it is still "Untitled" and untouched by the user.
  function addFiles(list: FileList | null) {
    const accepted = Array.from(list ?? []).filter((f) => isAcceptedFile(f.name));
    if (accepted.length === 0) return;
    setFiles((current) => [...current, ...accepted]);
    if (!titleTouched && (name.trim() === "" || name.trim() === DEFAULT_NAME)) {
      setName(courseNameFromFile(accepted[0].name));
    }
  }

  return (
    <div
      className="fixed inset-0 z-30 flex items-center justify-center bg-ink/40 p-4"
      onMouseDown={(e) => e.target === e.currentTarget && onClose()}
    >
      <form
        role="dialog"
        aria-modal="true"
        aria-labelledby="new-workspace-title"
        onSubmit={(e) => {
          e.preventDefault();
          if (!busy) onCreate(name.trim() || DEFAULT_NAME, files);
        }}
        className="w-full max-w-lg rounded-[28px] bg-surface p-7 shadow-xl"
      >
        <div className="flex items-start justify-between gap-4">
          <h2 id="new-workspace-title" className="font-serif text-[28px]">
            New workspace
          </h2>
          <button type="button" aria-label="Close" onClick={onClose} className="rounded-full px-3 py-1 text-xl">
            ×
          </button>
        </div>
        <p className="mt-1 text-[15px] text-muted">
          Create a workspace for one course. You can add exam papers now or later.
        </p>

        <label className="mt-6 block text-[11px] tracking-wide text-muted">
          COURSE NAME
          <input
            value={name}
            onChange={(e) => {
              setTitleTouched(true);
              setName(e.target.value);
            }}
            autoFocus
            className="mt-1 block w-full rounded-xl border border-brand/40 bg-surface px-4 py-3 text-[17px] normal-case tracking-normal text-ink"
          />
          <span className="mt-1 block normal-case tracking-normal">
            Auto filled from your uploaded files. You can edit it.
          </span>
        </label>

        <p className="mt-5 text-[13px]">Add exam papers (optional)</p>
        <div
          onDragOver={(e) => {
            e.preventDefault();
            setDragging(true);
          }}
          onDragLeave={() => setDragging(false)}
          onDrop={(e) => {
            e.preventDefault();
            setDragging(false);
            addFiles(e.dataTransfer.files);
          }}
          className={`mt-2 flex flex-col items-center gap-2 rounded-2xl border-2 border-dashed border-brand px-4 py-6 text-center ${
            dragging ? "bg-accent/30" : "bg-bg"
          }`}
        >
          <p className="text-[15px]">Drag and drop exam papers</p>
          <button
            type="button"
            onClick={() => fileInput.current?.click()}
            className="rounded-full border border-brand/40 bg-surface px-4 py-1.5 text-[13px]"
          >
            Browse files
          </button>
          <p className="text-[11px] text-muted">PDF, JPG, PNG or HEIC</p>
          <input
            ref={fileInput}
            type="file"
            multiple
            accept=".pdf,.jpg,.jpeg,.png,.heic"
            className="hidden"
            onChange={(e) => {
              addFiles(e.target.files);
              e.target.value = "";
            }}
          />
        </div>
        {files.length > 0 && (
          <ul className="mt-3 space-y-1 text-[13px]">
            {files.map((file, i) => (
              <li key={`${file.name}-${i}`} className="flex items-center gap-2">
                <span className="text-brand">▤</span> {file.name}
              </li>
            ))}
          </ul>
        )}

        {error && (
          <p role="alert" className="mt-4 rounded-xl bg-danger-bg px-3 py-2 text-[13px] text-[#b3392f]">
            {error}
          </p>
        )}

        <div className="mt-7 flex justify-end gap-3">
          <button type="button" onClick={onClose} className="rounded-full border border-brand/40 px-5 py-2.5 text-[15px]">
            Cancel
          </button>
          <button
            type="submit"
            disabled={busy}
            className="rounded-full bg-brand px-5 py-2.5 text-[15px] text-white disabled:opacity-60"
          >
            {busy ? (files.length > 0 ? "Creating and uploading…" : "Creating…") : "Create workspace"}
          </button>
        </div>
      </form>
    </div>
  );
}
