"use client";

import { useState } from "react";
import type { Workspace } from "@/lib/types";

// UTC keeps the server and browser rendering the same date.
function formatDate(iso: string) {
  return new Date(iso).toLocaleDateString("en-US", { month: "short", day: "numeric", year: "numeric", timeZone: "UTC" });
}

const SUB_PART_START = /^(?:\(?[a-zA-Z0-9]{1,3}\)|[a-zA-Z]\.|[0-9]{1,2}\.|[-•*])\s+/;

// Splits multi-part exam prompts onto separate lines so sub-questions stack vertically.
function splitQuestionLines(text: string): string[] {
  return text
    .split(/\r?\n/)
    .flatMap((raw) => {
      const normalized = raw
        .trim()
        // Insert a break before inline sub-question markers such as (a), (b), a), b), 1., 2.
        .replace(/([.:;?!])\s+(?=(?:\([a-zA-Z0-9]{1,3}\)|[a-zA-Z]\)|[a-zA-Z]\.|[0-9]{1,2}[.)])\s+)/g, "$1\n")
        .replace(/\s+(?=\((?:[a-h]|[ivx]{1,4}|[1-9])\)\s+[A-Z])/g, "\n");
      return normalized.split("\n");
    })
    .map((line) => line.trim())
    .filter(Boolean);
}

export function ExamPrediction({ ws }: { ws: Workspace }) {
  const [collapsed, setCollapsed] = useState(false);
  const { context, predictions } = ws;
  if (predictions.length === 0) return null;
  const total = ws.predictionTotal ?? predictions.length;

  return (
    <section className="rounded-[28px] bg-surface p-6 shadow-sm">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <h2 className="text-[22px]">Exam prediction</h2>
          <p className="text-[11px] text-muted">
            {context.examType} exam · {context.lecturer}
          </p>
        </div>
        <div className="flex items-center gap-2">
          <span className="rounded-full bg-success-bg px-3 py-1 text-[11px] text-[#1f7a46]">Auto updated</span>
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
          {context.date && (
            <div className="mt-5 flex items-center justify-between rounded-2xl bg-bg px-5 py-4">
              <div className="flex items-baseline gap-3">
                <span className="font-serif text-[44px] leading-none">{context.daysLeft}</span>
                <span className="text-[15px]">days until your exam</span>
              </div>
              <span className="text-[13px] text-muted">Exam date: {formatDate(context.date)}</span>
            </div>
          )}

          <ol className="mt-5 space-y-3">
            {predictions.map((p) => {
              const lines = splitQuestionLines(p.question);
              return (
                <li key={p.rank} className="flex items-start gap-4 rounded-2xl bg-surface p-4 shadow-sm">
                  <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-accent text-[15px]">
                    {p.rank}
                  </span>
                  <div className="min-w-0 flex-1">
                    <div className="space-y-1.5 text-[15px] leading-relaxed">
                      {lines.map((line, i) => {
                        const isSubPart = i > 0 && SUB_PART_START.test(line);
                        return (
                          <p
                            key={`${p.rank}-${i}`}
                            className={`whitespace-pre-line break-words ${
                              isSubPart ? "border-l-2 border-brand/25 pl-3 text-[14px]" : ""
                            }`}
                          >
                            {line}
                          </p>
                        );
                      })}
                    </div>
                    <div className="mt-3 flex flex-wrap items-center gap-3">
                      <span className="rounded-full bg-bg px-3 py-1 text-[11px] text-brand">{p.topic}</span>
                      <span className="text-[11px] text-muted">{p.frequencyLabel}</span>
                    </div>
                  </div>
                </li>
              );
            })}
          </ol>

          <button type="button" className="mt-4 rounded-full border border-brand/40 px-4 py-2 text-[13px]">
            View all {total} predictions
          </button>
        </>
      )}
    </section>
  );
}
