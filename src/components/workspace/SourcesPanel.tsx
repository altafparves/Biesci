"use client";

import { useEffect, useRef, useState } from "react";
import {
  ApiError,
  confirmQuestionTags,
  errorMessage,
  saveExamContext,
  updateQuestionTags,
  uploadSourceFiles,
} from "@/lib/api";
import { takePendingUpload } from "@/lib/pendingUpload";
import { ProgressBar, SkeletonLine, Spinner } from "./Loading";
import type { ExamContext, ExamFile, ExtractedQuestion, Workspace } from "@/lib/types";

const statusStyle: Record<ExamFile["status"], string> = {
  processing: "bg-bg text-brand",
  done: "bg-success-bg text-[#1f7a46]",
  needs_review: "bg-warn-bg text-[#8a6d00]",
  failed: "bg-danger-bg text-[#b3392f]",
};
const statusLabel: Record<ExamFile["status"], string> = {
  processing: "Reading",
  done: "Done",
  needs_review: "Needs review",
  failed: "Failed",
};

const ACCEPTED_EXTENSIONS = [".pdf", ".jpg", ".jpeg", ".png", ".heic"];
const RECENT_YEARS = 3; // newer years are listed directly, older ones sit behind a toggle
const EXAM_TYPES = ["Final", "Midterm", "Quiz"];

function Pill({ className, children }: { className: string; children: React.ReactNode }) {
  return <span className={`shrink-0 whitespace-nowrap rounded-full px-2.5 py-0.5 text-[11px] ${className}`}>{children}</span>;
}

function isAccepted(name: string) {
  const lower = name.toLowerCase();
  return ACCEPTED_EXTENSIONS.some((ext) => lower.endsWith(ext));
}

// F4: the nested card that asks the user to confirm a low-confidence tag before it is saved.
function TagReviewCard({
  question,
  onConfirm,
  onEditTopic,
}: {
  question: ExtractedQuestion;
  onConfirm: () => void;
  onEditTopic: (value: string) => void;
}) {
  const [editing, setEditing] = useState(false);
  const [draft, setDraft] = useState(question.tags.topic.value);
  const rows = [
    question.tags.course,
    question.tags.topic,
    question.tags.year,
    question.tags.lecturer,
    question.tags.type,
  ];

  function saveTopic() {
    const value = draft.trim();
    if (value) onEditTopic(value);
    setEditing(false);
  }

  return (
    <div className="mt-2 rounded-xl border border-warn-bg bg-bg p-3">
      <div className="flex items-center justify-between text-[11px] text-muted">
        <span>{question.numberLabel}</span>
        {!editing && (
          <button type="button" onClick={() => setEditing(true)} className="text-brand">
            ✎ Edit
          </button>
        )}
      </div>
      <p className="mt-1 text-[13px]">{question.text}</p>

      <dl className="mt-2 space-y-1.5">
        {rows.map((tag) => (
          <div key={tag.label} className="flex items-center gap-2 text-[13px]">
            <dt className="w-16 text-muted">{tag.label}</dt>
            <dd className="flex flex-1 items-center gap-2">
              {tag.label === "Topic" && editing ? (
                <input
                  aria-label="Topic"
                  value={draft}
                  onChange={(e) => setDraft(e.target.value)}
                  onKeyDown={(e) => e.key === "Enter" && saveTopic()}
                  className="min-w-0 flex-1 rounded-lg border border-brand/40 bg-surface px-2 py-1"
                  autoFocus
                />
              ) : (
                <span>{tag.value}</span>
              )}
              <Pill className={tag.lowConfidence ? "bg-warn-bg text-[#8a6d00]" : "bg-success-bg text-[#1f7a46]"}>
                {tag.confidence}%{tag.lowConfidence ? " Low" : ""}
              </Pill>
            </dd>
          </div>
        ))}
      </dl>

      {question.tags.topic.lowConfidence && (
        <p className="mt-2 text-[11px] text-[#8a6d00]">Low confidence tag. Confirm before saving.</p>
      )}

      <div className="mt-3 flex gap-2">
        {editing ? (
          <button type="button" onClick={saveTopic} className="rounded-full bg-brand px-4 py-1.5 text-[13px] text-white">
            Save tag
          </button>
        ) : (
          <>
            <button type="button" onClick={onConfirm} className="rounded-full bg-brand px-4 py-1.5 text-[13px] text-white">
              Confirm tags
            </button>
            <button
              type="button"
              onClick={() => setEditing(true)}
              className="rounded-full border border-brand/40 px-4 py-1.5 text-[13px]"
            >
              Edit tag
            </button>
          </>
        )}
      </div>
    </div>
  );
}

function FileRow({
  file,
  onConfirm,
  onEditTopic,
}: {
  file: ExamFile;
  onConfirm: (questionId: string) => void;
  onEditTopic: (questionId: string, value: string) => void;
}) {
  const pending = file.status === "needs_review" ? (file.reviewQuestions ?? []).filter((q) => !q.confirmed) : [];
  return (
    <li className="overflow-hidden rounded-xl bg-surface p-2.5 shadow-sm">
      <div className="flex min-w-0 items-center gap-2.5">
        <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-bg text-brand">▤</span>
        <div className="min-w-0 flex-1">
          <p title={file.name} className="truncate text-[13px] font-medium leading-tight">
            {file.name}
          </p>
          <p title={file.meta} className="mt-0.5 truncate text-[11px] text-muted">
            {file.meta}
          </p>
          {file.status === "failed" && (
            <p className="text-[11px] leading-snug text-[#b3392f]">
              {(file.errorReason ?? "Could not read this file").replace(/\.$/, "")}.{" "}
              <button type="button" className="underline">
                Retry
              </button>
            </p>
          )}
        </div>
        <Pill className={`inline-flex shrink-0 items-center gap-1 ${statusStyle[file.status]}`}>
          {file.status === "processing" && <Spinner className="h-3 w-3" />}
          {statusLabel[file.status]}
        </Pill>
      </div>
      {pending.map((q) => (
        <TagReviewCard
          key={q.id}
          question={q}
          onConfirm={() => onConfirm(q.id)}
          onEditTopic={(value) => onEditTopic(q.id, value)}
        />
      ))}
    </li>
  );
}

export function SourcesPanel({
  ws,
  onRefresh,
  onUploadingChange,
  locked,
}: {
  ws: Workspace;
  onRefresh: () => Promise<void>;
  onUploadingChange: (count: number) => void; // files whose upload request is in flight
  locked: boolean; // uploading, reading or generating: no new files, no context changes
}) {
  const [synced, setSynced] = useState(ws);
  const [files, setFiles] = useState<ExamFile[]>(ws.files);
  const [open, setOpen] = useState<number | null>(ws.years[ws.years.length - 1] ?? null);
  const [showOlder, setShowOlder] = useState(false);
  const [showDetails, setShowDetails] = useState(false);
  const [dragging, setDragging] = useState(false);
  const [context, setContext] = useState<ExamContext>(ws.context);
  const [dirty, setDirty] = useState(false);
  const [savingContext, setSavingContext] = useState(false);
  const [uploading, setUploading] = useState<{ id: number; name: string }[]>([]);
  const [error, setError] = useState<string | null>(null);
  const fileInput = useRef<HTMLInputElement>(null);
  const uploadCount = useRef(0); // gives each pending upload a unique id

  // Follow the workspace after a refresh, without overwriting context the user is still editing.
  if (synced !== ws) {
    setSynced(ws);
    setFiles(ws.files);
    if (!dirty) setContext(ws.context);
  }

  const years = [...new Set([...ws.years, ...files.map((f) => f.year)])].sort((a, b) => b - a);
  const recentYears = years.slice(0, RECENT_YEARS);
  const olderYears = years.slice(RECENT_YEARS);
  const olderFileCount = files.filter((f) => olderYears.includes(f.year)).length;

  // Every file is in exactly one bucket, so the counts always add up to the total.
  const processing = files.filter((f) => f.status === "processing").length;
  const ready = files.filter((f) => f.status === "done").length;
  const needsReview = files.filter((f) => f.status === "needs_review").length;
  const failed = files.filter((f) => f.status === "failed").length;
  const succeeded = ready + needsReview; // a file that needs tag review was still read successfully
  const uploadingNow = uploading.length > 0;
  const finishedShare = files.length === 0 ? 0 : ((files.length - processing) / files.length) * 100;

  // Tell the page how many uploads are in flight, and warn before the tab closes mid-upload.
  useEffect(() => {
    onUploadingChange(uploading.length);
  }, [uploading.length, onUploadingChange]);
  useEffect(() => {
    if (uploading.length === 0) return;
    const warn = (e: BeforeUnloadEvent) => {
      e.preventDefault();
      e.returnValue = ""; // some browsers need this to show their prompt
    };
    window.addEventListener("beforeunload", warn);
    return () => window.removeEventListener("beforeunload", warn);
  }, [uploading.length]);

  function addFiles(list: FileList | null) {
    if (locked) return;
    const accepted = Array.from(list ?? []).filter((f) => isAccepted(f.name));
    if (accepted.length > 0) void uploadFiles(accepted);
  }

  async function uploadFiles(accepted: File[]) {
    const pending = accepted.map((f) => ({ id: (uploadCount.current += 1), name: f.name }));
    setUploading((current) => [...current, ...pending]);
    setError(null);
    try {
      const result = await uploadSourceFiles(ws.id, accepted);
      if (result.files.length > 0) setOpen(Math.max(...result.files.map((f) => f.year)));
      await onRefresh();
    } catch (cause) {
      setError(
        cause instanceof ApiError && cause.status === 402
          ? `Upload blocked by your plan. ${cause.message}`
          : `Upload failed. ${errorMessage(cause)}`,
      );
    } finally {
      setUploading((current) => current.filter((item) => !pending.includes(item)));
    }
  }

  // Files chosen in the New workspace dialog arrive here and are uploaded straight away.
  useEffect(() => {
    const waiting = takePendingUpload(ws.id);
    if (waiting.length > 0) void uploadFiles(waiting);
    // eslint-disable-next-line react-hooks/exhaustive-deps -- runs once per workspace
  }, [ws.id]);

  // Updates one extracted question; the file turns "done" once no question still needs review.
  function updateQuestion(fileId: string, questionId: string, change: (q: ExtractedQuestion) => ExtractedQuestion) {
    setFiles((current) =>
      current.map((file) => {
        if (file.id !== fileId) return file;
        const reviewQuestions = (file.reviewQuestions ?? []).map((q) => (q.id === questionId ? change(q) : q));
        const stillPending = reviewQuestions.some((q) => !q.confirmed);
        return { ...file, reviewQuestions, status: stillPending ? file.status : "done" };
      }),
    );
  }

  // The change shows at once; the refresh afterwards restores the server's version if saving failed.
  async function persist(save: () => Promise<unknown>) {
    setError(null);
    try {
      await save();
      await onRefresh();
    } catch (cause) {
      setError(`Your change was not saved. ${errorMessage(cause)}`);
      setFiles(ws.files);
    }
  }

  const confirmQuestion = (fileId: string, questionId: string) => {
    updateQuestion(fileId, questionId, (q) => ({
      ...q,
      confirmed: true,
      tags: { ...q.tags, topic: { ...q.tags.topic, lowConfidence: false } },
    }));
    void persist(() => confirmQuestionTags(ws.id, questionId));
  };

  const editTopic = (fileId: string, questionId: string, value: string) => {
    updateQuestion(fileId, questionId, (q) => ({
      ...q,
      tags: { ...q.tags, topic: { ...q.tags.topic, value, confidence: 100, lowConfidence: false } },
    }));
    void persist(() => updateQuestionTags(ws.id, questionId, { topic: value }));
  };

  async function saveContext() {
    if (savingContext || locked || !dirty) return;
    setSavingContext(true);
    setError(null);
    try {
      setContext(await saveExamContext(ws.id, context));
      setDirty(false);
      await onRefresh();
    } catch (cause) {
      setError(`Exam context: ${errorMessage(cause)}`);
    } finally {
      setSavingContext(false);
    }
  }

  function changeContext<K extends keyof ExamContext>(key: K, value: ExamContext[K]) {
    const next = { ...context, [key]: value };
    setContext(next);
    setDirty(
      next.examType !== ws.context.examType ||
        next.lecturer !== ws.context.lecturer ||
        next.date !== ws.context.date ||
        (next.syllabus ?? "") !== (ws.context.syllabus ?? ""),
    );
  }

  function renderYear(y: number) {
    const yearFiles = files.filter((f) => f.year === y);
    const isOpen = open === y;
    return (
      <div key={y}>
        <button
          type="button"
          onClick={() => setOpen(isOpen ? null : y)}
          className={`flex w-full items-center gap-3 rounded-xl border px-4 py-2.5 text-left ${
            isOpen ? "border-transparent bg-bg" : "border-brand/40 bg-surface"
          }`}
        >
          <svg
            aria-hidden
            viewBox="0 0 20 20"
            className={`h-4 w-4 shrink-0 text-muted transition-transform ${isOpen ? "rotate-90" : ""}`}
            fill="none"
            stroke="currentColor"
            strokeWidth="2"
            strokeLinecap="round"
            strokeLinejoin="round"
          >
            <path d="m7.5 5 5 5-5 5" />
          </svg>
          <span className="min-w-0 flex-1 truncate">{y}</span>
          <span className="shrink-0 text-[11px] text-muted">{yearFiles.length} files</span>
        </button>
        {isOpen && (
          <ul className="mt-2 space-y-2">
            {yearFiles.map((f) => (
              <FileRow
                key={f.id}
                file={f}
                onConfirm={(questionId) => confirmQuestion(f.id, questionId)}
                onEditTopic={(questionId, value) => editTopic(f.id, questionId, value)}
              />
            ))}
          </ul>
        )}
      </div>
    );
  }

  return (
    <aside id="sources-panel" className="rounded-[28px] bg-surface p-5 shadow-sm">
      <div className="flex items-center justify-between">
        <h2 className="text-[22px]">Sources</h2>
        <Pill className="bg-bg text-muted">{files.length} files</Pill>
      </div>

      {/* F2: dropzone with a hidden file input behind the Browse button */}
      <div
        aria-disabled={locked}
        onDragOver={(e) => {
          e.preventDefault();
          if (!locked) setDragging(true);
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={(e) => {
          e.preventDefault();
          setDragging(false);
          addFiles(e.dataTransfer.files);
        }}
        className={`mt-4 flex w-full flex-col items-center gap-3 rounded-2xl border-2 border-dashed px-4 py-5 text-center transition ${
          locked ? "cursor-not-allowed border-line bg-bg opacity-60" : "border-brand/70 hover:border-brand"
        } ${dragging ? "border-brand bg-accent/30" : "bg-bg"}`}
      >
        <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-full bg-accent text-xl font-medium text-ink shadow-xs">
          +
        </span>
        <div className="space-y-0.5">
          <p className="text-[13.5px] font-medium leading-snug text-ink">Drag &amp; drop exam papers</p>
          <p className="text-[11px] leading-relaxed text-muted">
            {locked ? "Wait until your papers are processed" : "PDF, JPG, PNG, or HEIC"}
          </p>
        </div>
        <button
          type="button"
          data-browse-files
          disabled={locked}
          onClick={() => fileInput.current?.click()}
          className="cursor-pointer rounded-full border border-brand/40 bg-surface px-4 py-1.5 text-[12.5px] font-medium text-ink shadow-xs transition hover:border-brand hover:text-brand disabled:cursor-not-allowed disabled:text-disabled"
        >
          Browse files
        </button>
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
        <>
          <div className="mt-3 flex items-center justify-between text-[13px]">
            <span>
              {succeeded} succeeded, {failed} failed
              {processing > 0 && `, ${processing} reading`}
            </span>
            <button type="button" onClick={() => setShowDetails((v) => !v)} className="text-brand">
              Details {showDetails ? "⌃" : "⌄"}
            </button>
          </div>
          {showDetails && (
            <ul className="mt-2 space-y-1 text-[11px] text-muted">
              {files
                .filter((f) => f.status !== "done")
                .map((f) => (
                  <li key={f.id}>
                    {f.name}:{" "}
                    {f.status === "failed"
                      ? (f.errorReason ?? "Failed")
                      : f.status === "processing"
                        ? "Reading…"
                        : "Read; waiting for tag review"}
                  </li>
                ))}
              {failed + needsReview + processing === 0 && <li>All files were read successfully.</li>}
            </ul>
          )}
          <div className="mt-3 flex flex-wrap gap-2">
            {processing > 0 && <Pill className="bg-bg text-brand">{processing} reading</Pill>}
            <Pill className="bg-success-bg text-[#1f7a46]">{ready} ready</Pill>
            <Pill className="bg-warn-bg text-[#8a6d00]">{needsReview} needs review</Pill>
            <Pill className="bg-danger-bg text-[#b3392f]">{failed} failed</Pill>
          </div>
        </>
      )}

      {error && (
        <p role="alert" className="mt-3 rounded-xl bg-danger-bg px-3 py-2 text-[13px] text-[#b3392f]">
          {error}
        </p>
      )}
      {(uploadingNow || processing > 0) && (
        <div role="status" aria-live="polite" className="mt-3 rounded-2xl bg-bg p-3">
          <p className="flex items-center gap-2 text-[13px]">
            <Spinner />
            {uploadingNow
              ? `Uploading ${uploading.length} ${uploading.length === 1 ? "file" : "files"}. Keep this tab open.`
              : `Reading papers: ${files.length - processing} of ${files.length} done`}
          </p>
          <div className="mt-2">
            <ProgressBar
              label="Upload and reading progress"
              value={uploadingNow ? undefined : finishedShare}
            />
          </div>
        </div>
      )}
      {uploadingNow && (
        <ul className="mt-3 space-y-2">
          {uploading.map((item) => (
            <li key={item.id} className="flex items-center gap-3 rounded-xl bg-surface p-3 shadow-sm">
              <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-bg">
                <Spinner />
              </span>
              <span className="min-w-0 flex-1">
                <span className="block truncate text-[15px]">{item.name}</span>
                <SkeletonLine className="mt-1.5 h-2.5 w-24" />
              </span>
              <Pill className="bg-bg text-brand">Uploading</Pill>
            </li>
          ))}
        </ul>
      )}

      <div className="mt-4 space-y-2">
        {files.length === 0 && !uploadingNow && <p className="text-[13px] text-muted">No papers yet. Add some to get started.</p>}
        {recentYears.map(renderYear)}
        {olderYears.length > 0 && (
          <>
            <button
              type="button"
              onClick={() => setShowOlder((v) => !v)}
              className="w-full rounded-xl px-4 py-2 text-left text-[13px] text-brand"
            >
              {showOlder ? "Hide" : "Show"} {[...olderYears].reverse().join(" and ")} ({olderFileCount} files)
            </button>
            {showOlder && olderYears.map(renderYear)}
          </>
        )}
      </div>

      {/* F5: editable exam context */}
      <form
        data-exam-context
        className="mt-6 rounded-2xl bg-bg p-4"
        onSubmit={(e) => {
          e.preventDefault();
          void saveContext();
        }}
      >
        <div className="flex items-center justify-between">
          <h3 className="text-[15px]">Exam context</h3>
          <Pill className={dirty ? "bg-warn-bg text-[#8a6d00]" : "bg-success-bg text-[#1f7a46]"}>
            {dirty ? "Unsaved" : "Saved"}
          </Pill>
        </div>

        <label className="mt-3 block text-[11px] text-muted">
          Exam type
          <div className="relative mt-1">
            <select
              value={context.examType}
              onChange={(e) => changeContext("examType", e.target.value)}
              className="block w-full cursor-pointer appearance-none rounded-lg border border-brand/40 bg-surface py-2 pl-3 pr-9 text-[15px] text-ink outline-none transition focus-visible:border-brand focus-visible:ring-2 focus-visible:ring-brand/25"
            >
              {EXAM_TYPES.map((t) => (
                <option key={t}>{t}</option>
              ))}
            </select>
            <svg
              aria-hidden
              viewBox="0 0 20 20"
              className="pointer-events-none absolute right-3 top-1/2 h-4 w-4 -translate-y-1/2 text-brand"
              fill="none"
              stroke="currentColor"
              strokeWidth="2"
              strokeLinecap="round"
              strokeLinejoin="round"
            >
              <path d="m5 7.5 5 5 5-5" />
            </svg>
          </div>
        </label>

        <label className="mt-3 block text-[11px] text-muted">
          Lecturer
          <input
            value={context.lecturer}
            onChange={(e) => changeContext("lecturer", e.target.value)}
            className="mt-1 block w-full rounded-lg border border-brand/40 bg-surface px-3 py-2 text-[15px] text-ink"
          />
        </label>

        <label className="mt-3 block text-[11px] text-muted">
          Exam date
          <input
            type="date"
            min={new Date().toISOString().split("T")[0]}
            value={context.date}
            onChange={(e) => changeContext("date", e.target.value)}
            className="mt-1 block w-full rounded-lg border border-brand/40 bg-surface px-3 py-2 text-[15px] text-ink"
          />
        </label>

        <label className="mt-3 block text-[11px] text-muted">
          Syllabus
          <textarea
            rows={3}
            value={context.syllabus ?? ""}
            onChange={(e) => changeContext("syllabus", e.target.value)}
            className="mt-1 block w-full rounded-lg border border-brand/40 bg-surface px-3 py-2 text-[15px] text-ink"
          />
        </label>

        <button
          type="submit"
          disabled={locked || savingContext || !dirty}
          className="mt-4 flex w-full cursor-pointer items-center justify-center gap-2 rounded-full bg-brand px-4 py-2.5 text-[15px] text-white transition hover:bg-brand-deep active:scale-[0.99] disabled:cursor-not-allowed disabled:bg-skeleton disabled:text-disabled disabled:hover:bg-skeleton"
        >
          {savingContext && <Spinner className="h-4 w-4 border-white border-t-transparent" />}
          {locked ? "Available once processing finishes" : savingContext ? "Saving…" : dirty ? "Save context" : "Saved"}
        </button>
      </form>
    </aside>
  );
}
