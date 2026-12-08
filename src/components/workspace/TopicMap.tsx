"use client";

import { useState } from "react";
import type { TopicRow, Workspace } from "@/lib/types";

type ExamTypeFilter = "All" | "Final" | "Midterm";

const EXAM_TYPE_OPTIONS: ExamTypeFilter[] = ["All", "Final", "Midterm"];

const cell: Record<number, string> = {
  0: "border border-dashed border-line text-line",
  1: "bg-[#d0eef9] text-ink",
  2: "bg-[#a6dcf0] text-ink",
  3: "bg-[#6dc8e6] text-ink",
  4: "bg-brand text-white",
};

// Per-year counts of one topic for the selected filters. Without a filter the row's own totals are used.
function filteredCounts(row: TopicRow, years: number[], examType: ExamTypeFilter, lecturer: string) {
  if (examType === "All" && lecturer === "All") return row.counts;

  const counts: Record<number, number> = {};
  for (const year of years) {
    counts[year] = (row.slices ?? [])
      .filter((s) => (examType === "All" || s.examType === examType) && (lecturer === "All" || s.lecturer === lecturer))
      .reduce((sum, s) => sum + (s.counts[year] ?? 0), 0);
  }
  return counts;
}

function Segmented<T extends string>({
  label,
  options,
  value,
  onChange,
}: {
  label: string;
  options: T[];
  value: T;
  onChange: (next: T) => void;
}) {
  return (
    <div role="group" aria-label={label} className="flex items-center gap-2 text-[13px]">
      <span className="text-muted">{label}</span>
      <div className="flex rounded-full border border-brand/40 p-0.5">
        {options.map((option) => (
          <button
            key={option}
            type="button"
            aria-pressed={option === value}
            onClick={() => onChange(option)}
            className={`rounded-full px-3 py-1.5 ${option === value ? "bg-brand text-white" : "text-ink"}`}
          >
            {option}
          </button>
        ))}
      </div>
    </div>
  );
}

export function TopicMap({ ws }: { ws: Workspace }) {
  const [examType, setExamType] = useState<ExamTypeFilter>("All");
  const [lecturer, setLecturer] = useState("All");

  const lecturers = ["All", ...new Set(ws.topicMap.flatMap((row) => (row.slices ?? []).map((s) => s.lecturer)))];

  return (
    <section className="rounded-[28px] bg-surface p-6 shadow-sm">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <h2 className="text-[22px]">Topic map</h2>
          <p className="text-[11px] text-muted">Questions per topic, by year</p>
        </div>
        <div className="flex flex-col items-end gap-2">
          <Segmented label="Exam type" options={EXAM_TYPE_OPTIONS} value={examType} onChange={setExamType} />
          <label className="flex items-center gap-2 text-[13px]">
            <span className="text-muted">Lecturer</span>
            <div className="relative">
              <select
                aria-label="Lecturer"
                value={lecturer}
                onChange={(e) => setLecturer(e.target.value)}
                className="max-w-[220px] cursor-pointer appearance-none truncate rounded-full border border-brand/40 bg-surface py-1.5 pl-3.5 pr-8 text-[13px] text-ink outline-none transition hover:border-brand focus-visible:border-brand focus-visible:ring-2 focus-visible:ring-brand/25"
              >
                {lecturers.map((opt) => (
                  <option key={opt} value={opt}>
                    {opt}
                  </option>
                ))}
              </select>
              <svg
                aria-hidden
                viewBox="0 0 20 20"
                className="pointer-events-none absolute right-2.5 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-brand"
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
        </div>
      </div>

      <div className="mt-6 overflow-x-auto">
        <div
          className="grid min-w-[420px] items-center gap-x-2 gap-y-2"
          style={{ gridTemplateColumns: `minmax(140px, 200px) repeat(${ws.years.length}, minmax(48px, 1fr))` }}
        >
          <div />
          {ws.years.map((y) => (
            <div key={y} className="text-center text-sm text-muted">
              {y}
            </div>
          ))}
          {ws.topicMap.map((row) => {
            const counts = filteredCounts(row, ws.years, examType, lecturer);
            const never = ws.years.every((y) => (counts[y] ?? 0) === 0);
            const everyYear = ws.years.every((y) => (counts[y] ?? 0) > 0);
            return (
              <div key={row.topic} className="contents">
                <div
                  title={row.topic}
                  className={`flex min-w-0 items-center gap-2 text-[14px] ${never ? "text-brand/60" : ""}`}
                >
                  {everyYear && <span className="h-2 w-2 shrink-0 rounded-full bg-accent" />}
                  <span className="truncate">{row.topic}</span>
                </div>
                {ws.years.map((y) => {
                  const n = counts[y] ?? 0;
                  return (
                    <div
                      key={y}
                      className={`flex h-9 items-center justify-center rounded-lg text-sm ${cell[Math.min(n, 4)]}`}
                    >
                      {n}
                    </div>
                  );
                })}
              </div>
            );
          })}
        </div>
      </div>

      <div className="mt-5 flex flex-wrap items-center gap-4 text-[11px] text-muted">
        <span className="flex items-center gap-1.5">
          <span className="h-2 w-2 rounded-full bg-accent" /> Appears every year
        </span>
        <span className="flex items-center gap-1.5">
          Fewer
          {[0, 1, 2, 3, 4].map((n) => (
            <span key={n} className={`inline-block h-3.5 w-3.5 rounded-full ${n === 0 ? "border border-brand/40" : cell[n].split(" ")[0]}`} />
          ))}
          More
        </span>
        <span>Faded row: never appears</span>
      </div>
    </section>
  );
}
