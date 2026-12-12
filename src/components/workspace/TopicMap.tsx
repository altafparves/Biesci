"use client";

import { useMemo, useState } from "react";
import { formatLecturerDisplay } from "@/lib/formatLecturer";
import type { TopicRow, Workspace } from "@/lib/types";
import { CompactSelect, type CompactSelectOption } from "./CompactSelect";

type ExamTypeFilter = "All" | "Final" | "Midterm" | "Quiz";

const EXAM_TYPE_OPTIONS: CompactSelectOption<ExamTypeFilter>[] = [
  { value: "All", displayLabel: "All", fullLabel: "All" },
  { value: "Final", displayLabel: "Final", fullLabel: "Final" },
  { value: "Midterm", displayLabel: "Midterm", fullLabel: "Midterm" },
  { value: "Quiz", displayLabel: "Quiz", fullLabel: "Quiz" },
];

const DEFAULT_VISIBLE_TOPICS = 8;

const cellScale: Record<number, string> = {
  0: "border border-dashed border-line/80 text-muted/60",
  1: "bg-tint-100 text-ink",
  2: "bg-tint-200 text-ink",
  3: "bg-tint-300 text-ink",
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

export function TopicMap({ ws }: { ws: Workspace }) {
  const [examType, setExamType] = useState<ExamTypeFilter>("All");
  const [lecturer, setLecturer] = useState("All");
  const [expanded, setExpanded] = useState(false);
  const [collapsed, setCollapsed] = useState(false);

  const lecturerOptions = useMemo<CompactSelectOption[]>(() => {
    const names = [...new Set(ws.topicMap.flatMap((row) => (row.slices ?? []).map((s) => s.lecturer)))].filter(Boolean);
    return [
      { value: "All", displayLabel: "All", fullLabel: "All" },
      ...names.map((name) => ({
        value: name,
        displayLabel: formatLecturerDisplay(name),
        fullLabel: name,
      })),
    ];
  }, [ws.topicMap]);

  const { activeRows, zeroRows } = useMemo(() => {
    const evaluated = ws.topicMap.map((row) => {
      const counts = filteredCounts(row, ws.years, examType, lecturer);
      let total = 0;
      let activeYears = 0;
      for (const y of ws.years) {
        const n = counts[y] ?? 0;
        total += n;
        if (n > 0) activeYears += 1;
      }
      const never = total === 0;
      const everyYear = ws.years.length > 0 && activeYears === ws.years.length;
      return { row, counts, total, activeYears, never, everyYear };
    });

    evaluated.sort((a, b) => {
      if (b.total !== a.total) return b.total - a.total;
      if (b.activeYears !== a.activeYears) return b.activeYears - a.activeYears;
      return a.row.topic.localeCompare(b.row.topic);
    });

    return {
      activeRows: evaluated.filter((item) => !item.never),
      zeroRows: evaluated.filter((item) => item.never),
    };
  }, [ws.topicMap, ws.years, examType, lecturer]);

  const totalTopics = activeRows.length + zeroRows.length;
  const visibleRows = expanded
    ? [...activeRows, ...zeroRows]
    : activeRows.slice(0, DEFAULT_VISIBLE_TOPICS);
  const canToggle = activeRows.length > DEFAULT_VISIBLE_TOPICS || (activeRows.length > 0 && zeroRows.length > 0);
  const isFiltered = examType !== "All" || lecturer !== "All";

  return (
    <section className="rounded-[28px] bg-surface p-6 shadow-sm">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div className="min-w-0">
          <h2 className="text-[22px] leading-tight">Topic map</h2>
          <p className="mt-0.5 text-[11px] text-muted">Questions per topic, by year</p>
        </div>
        <div className="flex flex-wrap items-center justify-end gap-2">
          {!collapsed && (
            <>
              <CompactSelect
                label="Exam type"
                options={EXAM_TYPE_OPTIONS}
                value={examType}
                onChange={(next) => {
                  setExamType(next);
                  setExpanded(false);
                }}
                triggerMaxWidthClass="max-w-[96px]"
              />
              <CompactSelect
                label="Lecturer"
                options={lecturerOptions}
                value={lecturer}
                onChange={(next) => {
                  setLecturer(next);
                  setExpanded(false);
                }}
                triggerMaxWidthClass="max-w-[160px]"
              />
            </>
          )}
          <button
            type="button"
            aria-expanded={!collapsed}
            onClick={() => setCollapsed((v) => !v)}
            className="shrink-0 cursor-pointer rounded-full border border-line/60 bg-bg px-3 py-1 text-[11px] font-medium text-muted transition hover:border-brand/40 hover:text-brand"
          >
            {collapsed ? "Show ⌄" : "Hide ⌃"}
          </button>
        </div>
      </div>

      {!collapsed && (
        <>
          {activeRows.length === 0 && !expanded ? (
        <div className="mt-5 flex flex-wrap items-center justify-between gap-3 rounded-2xl bg-bg px-4 py-4 text-[13px] text-muted">
          <span>No questions match the selected filters.</span>
          {isFiltered && (
            <button
              type="button"
              onClick={() => {
                setExamType("All");
                setLecturer("All");
              }}
              className="cursor-pointer rounded-full border border-brand/40 bg-surface px-3 py-1 text-[12px] text-brand transition hover:border-brand"
            >
              Reset filters
            </button>
          )}
        </div>
      ) : (
        <div className="mt-5 overflow-x-auto">
          <div
            className="grid items-center gap-x-2 gap-y-1.5"
            style={{
              gridTemplateColumns: `minmax(130px, 1.6fr) repeat(${ws.years.length}, minmax(44px, 1fr))`,
            }}
          >
            <div />
            {ws.years.map((y) => (
              <div key={y} className="pb-1 text-center text-xs font-medium text-muted">
                {y}
              </div>
            ))}
            {visibleRows.map(({ row, counts, never, everyYear }) => (
              <div key={row.topic} className="contents">
                <div
                  title={row.topic}
                  className={`flex min-w-0 items-center gap-2 pr-2 text-[13px] ${never ? "opacity-45" : ""}`}
                >
                  {everyYear && <span className="h-2 w-2 shrink-0 rounded-full bg-accent" />}
                  <span className="truncate">{row.topic}</span>
                </div>
                {ws.years.map((y) => {
                  const n = counts[y] ?? 0;
                  return (
                    <div
                      key={y}
                      className={`flex h-8 items-center justify-center rounded-lg text-xs font-medium ${
                        cellScale[Math.min(n, 4)]
                      } ${never ? "opacity-45" : ""}`}
                    >
                      {n}
                    </div>
                  );
                })}
              </div>
            ))}
          </div>
        </div>
      )}

      {canToggle && (
        <div className="mt-4 border-t border-line/40 pt-3 text-center">
          <button
            type="button"
            onClick={() => setExpanded((v) => !v)}
            className="inline-flex cursor-pointer items-center gap-1 rounded-full px-3 py-1 text-[12px] font-medium text-brand transition hover:bg-bg"
          >
            {expanded ? "Show top 8 ⌃" : `Show all ${totalTopics} topics ⌄`}
          </button>
        </div>
      )}

      <div className="mt-4 flex flex-wrap items-center gap-4 text-[11px] text-muted">
        <span className="flex items-center gap-1.5">
          <span className="h-2 w-2 rounded-full bg-accent" /> Appears every year
        </span>
        <span className="flex items-center gap-1.5">
          Fewer
          {[0, 1, 2, 3, 4].map((n) => (
            <span
              key={n}
              className={`inline-block h-3.5 w-3.5 rounded-full ${
                n === 0 ? "border border-dashed border-line" : cellScale[n].split(" ")[0]
              }`}
            />
          ))}
          More
        </span>
            <span>Faded row: never appears</span>
          </div>
        </>
      )}
    </section>
  );
}
