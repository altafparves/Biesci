"use client";

import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import { errorMessage, searchAcrossWorkspaces } from "@/lib/api";
import type { SearchResult } from "@/lib/types";

type FilterKey = "Course" | "Topic" | "Year" | "Lecturer";

const FILTERS: FilterKey[] = ["Course", "Topic", "Year", "Lecturer"];

// With a filter on, the query must match that one field of the result.
function fieldOf(result: SearchResult, filter: FilterKey): string {
  switch (filter) {
    case "Course":
      return result.workspaceName;
    case "Topic":
      return result.topic ?? "";
    case "Year":
      return String(result.year ?? "");
    case "Lecturer":
      return result.lecturer ?? "";
  }
}

const DEBOUNCE_MS = 300;

// F11: search questions and insights across every workspace.
export function GlobalSearch() {
  const [query, setQuery] = useState("");
  const [results, setResults] = useState<SearchResult[]>([]);
  // The query the results belong to. While it differs from what is typed, the answer is still pending.
  const [answeredFor, setAnsweredFor] = useState("");
  const [failure, setFailure] = useState<string | null>(null);
  const [filter, setFilter] = useState<FilterKey | null>(null);
  const [open, setOpen] = useState(false);
  const latest = useRef("");

  // Search once typing pauses. Each answer is checked against the latest query, so a slow answer to an
  // older query can never replace (or be mistaken for) the answer to the current one.
  useEffect(() => {
    const text = query.trim();
    latest.current = text;
    if (!text) return;
    const timer = window.setTimeout(() => {
      searchAcrossWorkspaces(text).then(
        (found) => {
          if (latest.current !== text) return;
          setResults(found);
          setFailure(null);
          setAnsweredFor(text);
        },
        (error) => {
          if (latest.current !== text) return;
          setResults([]);
          setFailure(errorMessage(error));
          setAnsweredFor(text);
        },
      );
    }, DEBOUNCE_MS);
    return () => window.clearTimeout(timer);
  }, [query]);

  function runSearch(text: string) {
    setQuery(text);
    setOpen(true);
  }

  const needle = query.trim().toLowerCase();
  const searching = needle !== "" && answeredFor.toLowerCase() !== needle;
  const visible = filter ? results.filter((r) => fieldOf(r, filter).toLowerCase().includes(needle)) : results;

  return (
    <div
      className="relative w-full max-w-xl"
      onFocus={() => setOpen(true)}
      onBlur={(e) => {
        if (!e.currentTarget.contains(e.relatedTarget)) setOpen(false);
      }}
      onKeyDown={(e) => e.key === "Escape" && setOpen(false)}
    >
      <label className="flex items-center gap-3 rounded-full bg-surface px-5 py-3.5 shadow-sm">
        <svg
          aria-hidden
          viewBox="0 0 24 24"
          className="h-6 w-6 shrink-0 text-brand"
          fill="none"
          stroke="currentColor"
          strokeWidth="2.2"
          strokeLinecap="round"
        >
          <circle cx="10.5" cy="10.5" r="6.5" />
          <path d="m15.5 15.5 5 5" />
        </svg>
        <input
          type="search"
          value={query}
          onChange={(e) => runSearch(e.target.value)}
          placeholder="Search questions and insights across all workspaces"
          aria-label="Search questions and insights across all workspaces"
          className="w-full bg-transparent text-[16px] outline-none placeholder:text-muted"
        />
      </label>

      {open && (
        <div className="absolute left-0 right-0 top-full z-20 mt-2 rounded-2xl bg-surface p-4 shadow-lg ring-1 ring-line/50">
          <div role="group" aria-label="Search filters" className="flex flex-wrap gap-2">
            {FILTERS.map((f) => (
              <button
                key={f}
                type="button"
                aria-pressed={filter === f}
                onClick={() => setFilter(filter === f ? null : f)}
                className={`rounded-full border px-3 py-1 text-[13px] ${
                  filter === f ? "border-transparent bg-brand text-white" : "border-brand/40"
                }`}
              >
                {f}
              </button>
            ))}
          </div>

          {needle === "" ? (
            <p className="mt-3 text-[13px] text-muted">Type to search all your workspaces.</p>
          ) : searching ? (
            <p role="status" className="mt-3 text-[13px] text-muted">
              Searching…
            </p>
          ) : failure ? (
            <p role="alert" className="mt-3 text-[13px] text-[#b3392f]">
              Search failed. {failure}
            </p>
          ) : visible.length === 0 ? (
            <p className="mt-3 text-[13px] text-muted">
              No matches for “{query.trim()}”{filter ? ` in ${filter.toLowerCase()}` : ""}.
            </p>
          ) : (
            <ul className="mt-3 max-h-80 space-y-1 overflow-y-auto">
              {visible.map((r, i) => (
                <li key={`${r.workspaceId}-${i}`}>
                  <Link
                    href={`/w/${r.workspaceId}`}
                    onClick={() => setOpen(false)}
                    className="block rounded-xl px-3 py-2 hover:bg-bg focus:bg-bg"
                  >
                    <span className="text-[15px]">{r.text}</span>
                    <span className="mt-1 flex flex-wrap items-center gap-2 text-[11px] text-muted">
                      <span className="rounded-full bg-bg px-2 py-0.5">
                        {r.kind === "question" ? "Question" : "Insight"}
                      </span>
                      <span>{r.workspaceName}</span>
                      {r.topic && <span>· {r.topic}</span>}
                      {r.year && <span>· {r.year}</span>}
                      {r.lecturer && <span>· {r.lecturer}</span>}
                    </span>
                  </Link>
                </li>
              ))}
            </ul>
          )}
        </div>
      )}
    </div>
  );
}
