"use client";

import { useState } from "react";
import type { ExamFile, Workspace } from "@/lib/types";

const statusStyle: Record<ExamFile["status"], string> = {
  done: "bg-success-bg text-[#1f7a46]",
  needs_review: "bg-warn-bg text-[#8a6d00]",
  failed: "bg-danger-bg text-[#b3392f]",
};
const statusLabel: Record<ExamFile["status"], string> = {
  done: "Done",
  needs_review: "Needs review",
  failed: "Failed",
};

function Pill({ className, children }: { className: string; children: React.ReactNode }) {
  return <span className={`rounded-full px-2.5 py-0.5 text-[11px] ${className}`}>{children}</span>;
}

export function SourcesPanel({ ws }: { ws: Workspace }) {
  const [open, setOpen] = useState<number | null>(ws.years[ws.years.length - 1]);
  const years = [...ws.years].sort((a, b) => b - a);

  return (
    <aside className="rounded-[28px] bg-surface p-6 shadow-sm">
      <div className="flex items-center justify-between">
        <h2 className="text-[22px]">Sources</h2>
        <Pill className="bg-bg text-muted">{ws.fileCount} files</Pill>
      </div>

      <button className="mt-4 flex w-full items-center gap-3 rounded-2xl border-2 border-dashed border-brand bg-bg p-4 text-left">
        <span className="flex h-10 w-10 items-center justify-center rounded-full bg-accent text-xl">+</span>
        <span>
          <span className="block text-[15px]">Add papers</span>
          <span className="block text-[11px] text-muted">PDF, JPG, PNG or HEIC</span>
        </span>
      </button>

      <div className="mt-3 flex gap-2">
        <Pill className="bg-success-bg text-[#1f7a46]">{ws.ready} ready</Pill>
        <Pill className="bg-warn-bg text-[#8a6d00]">{ws.needsReview} needs review</Pill>
        <Pill className="bg-danger-bg text-[#b3392f]">{ws.failed} failed</Pill>
      </div>

      <div className="mt-4 rounded-2xl bg-bg p-4">
        <div className="flex items-center justify-between text-sm text-muted">
          <span>Exam context</span>
          <button className="text-brand">✎ Edit</button>
        </div>
        <p className="mt-1 text-[15px]">
          {ws.context.examType} · {ws.context.lecturer}
        </p>
        <p className="mt-1 text-[11px] text-muted">
          {new Date(ws.context.date).toLocaleDateString("en-US", { month: "short", day: "numeric", year: "numeric" })}
          {" · "}
          {ws.context.daysLeft} days left
        </p>
      </div>

      <div className="mt-4 space-y-2">
        {years.map((y) => {
          const files = ws.files.filter((f) => f.year === y);
          const isOpen = open === y;
          return (
            <div key={y}>
              <button
                onClick={() => setOpen(isOpen ? null : y)}
                className={`flex w-full items-center gap-3 rounded-xl border px-4 py-2.5 text-left ${
                  isOpen ? "border-transparent bg-bg" : "border-brand/40 bg-surface"
                }`}
              >
                <span className="text-xs">{isOpen ? "⌄" : "›"}</span>
                <span className="flex-1">{y}</span>
                <span className="text-[11px] text-muted">{files.length} files</span>
              </button>
              {isOpen && (
                <ul className="mt-2 space-y-2">
                  {files.map((f) => (
                    <li key={f.id} className="flex items-center gap-3 rounded-xl bg-surface p-3 shadow-sm">
                      <span className="flex h-9 w-9 items-center justify-center rounded-lg bg-bg text-brand">▤</span>
                      <span className="flex-1">
                        <span className="block text-[15px]">{f.name}</span>
                        <span className="block text-[11px] text-muted">{f.meta}</span>
                      </span>
                      <Pill className={statusStyle[f.status]}>{statusLabel[f.status]}</Pill>
                    </li>
                  ))}
                </ul>
              )}
            </div>
          );
        })}
      </div>
    </aside>
  );
}
