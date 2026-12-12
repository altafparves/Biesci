"use client";

import { useState } from "react";
import { errorMessage, generatePracticeSet, regenerateInsight } from "@/lib/api";
import type { Workspace } from "@/lib/types";

const MIN_QUESTIONS = 1;
const MAX_QUESTIONS = 20;
const DEFAULT_QUESTIONS = 10;
const MAX_SUGGESTED_TOPICS = 5;

const tools = [
  { key: "topic-map", title: "Topic map", sub: "Topics by year", icon: "▦", tint: "bg-bg text-brand" },
  { key: "lecturer-dossier", title: "Lecturer dossier", sub: "Question style profile", icon: "☺", tint: "bg-warn-bg text-ink" },
  { key: "exam-prediction", title: "Exam prediction", sub: "Ranked likely questions", icon: "◎", tint: "bg-bg text-brand" },
];

export function StudioPanel({
  ws,
  onRefresh,
  locked = false,
}: {
  ws: Workspace;
  onRefresh: () => Promise<void>;
  locked?: boolean; // papers are still being uploaded, read or turned into insights
}) {
  const hasFiles = ws.files.length > 0;
  const hasContext = Boolean(ws.context.date?.trim() || ws.context.lecturer?.trim() || ws.context.syllabus?.trim());
  const [promptDismissed, setPromptDismissed] = useState(false);
  const [generating, setGenerating] = useState<Record<string, boolean>>({});
  const anyBusy = Object.values(generating).some(Boolean);
  const [error, setError] = useState<string | null>(null);
  const [count, setCount] = useState(DEFAULT_QUESTIONS);
  const [added, setAdded] = useState<string[]>([]); // topics the user typed in
  const [selected, setSelected] = useState<Set<string>>(new Set());
  const [addingTopic, setAddingTopic] = useState(false);
  const [newTopic, setNewTopic] = useState("");
  // Derived on every render, so it follows the topic map after a refresh.
  const suggested = [...new Set([...ws.topicMap.slice(0, MAX_SUGGESTED_TOPICS).map((row) => row.topic), ...added])];

  async function generate(key: string) {
    if (!hasFiles || locked || anyBusy) return;
    setGenerating((current) => ({ ...current, [key]: true }));
    setError(null);
    try {
      if (key === "practice-set") await generatePracticeSet(ws.id, count, Array.from(selected));
      else await regenerateInsight(ws.id, key);
      await onRefresh();
    } catch (cause) {
      const title = key === "practice-set" ? "Practice set" : (tools.find((t) => t.key === key)?.title ?? "Generation");
      setError(`${title} failed. ${errorMessage(cause)}`);
    } finally {
      setGenerating((current) => ({ ...current, [key]: false }));
    }
  }

  // Takes the user to the Exam context form in the Sources panel.
  function setContext() {
    const form = document.querySelector<HTMLElement>("[data-exam-context]");
    form?.scrollIntoView({ behavior: "smooth", block: "center" });
    form?.querySelector<HTMLElement>("select, input")?.focus({ preventScroll: true });
  }

  function toggleTopic(topic: string) {
    setSelected((current) => {
      const next = new Set(current);
      if (next.has(topic)) next.delete(topic);
      else next.add(topic);
      return next;
    });
  }

  function addTopic() {
    const topic = newTopic.trim();
    if (topic) {
      setAdded((current) => [...current, topic]);
      setSelected((current) => new Set(current).add(topic));
    }
    setNewTopic("");
    setAddingTopic(false);
  }

  return (
    <aside className="rounded-[28px] bg-surface p-5 shadow-sm">
      <h2 className="text-[22px]">Studio</h2>
      <p className="text-[11px] text-muted">
        {!hasFiles
          ? "Upload papers to unlock the generators."
          : locked
            ? "Available once your papers are processed."
            : "Regenerate insights on demand."}
      </p>

      {/* F5: shown after an upload until the user sets the exam context or skips it */}
      {hasFiles && !locked && !promptDismissed && !hasContext && (
        <div className="mt-4 rounded-2xl bg-warn-bg p-4">
          <p className="text-[11px] tracking-wide text-[#8a6d00]">UPLOAD COMPLETE</p>
          <p className="mt-1 text-[15px]">Which exam are you studying for?</p>
          <p className="mt-1 text-[11px] text-muted">
            Add your exam context to get sharper predictions. You can skip this and keep working.
          </p>
          <div className="mt-3 flex gap-2">
            <button type="button" onClick={setContext} className="rounded-full bg-brand px-4 py-1.5 text-[13px] text-white">
              Set context
            </button>
            <button
              type="button"
              onClick={() => setPromptDismissed(true)}
              className="rounded-full border border-brand/40 bg-surface px-4 py-1.5 text-[13px]"
            >
              Not now
            </button>
          </div>
        </div>
      )}

      {error && (
        <p role="alert" className="mt-4 rounded-xl bg-danger-bg px-3 py-2 text-[13px] text-[#b3392f]">
          {error}
        </p>
      )}

      <ul className="mt-4 space-y-3">
        {tools.map((t) => {
          const busy = generating[t.key] ?? false;
          return (
            <li key={t.key}>
              <button
                type="button"
                disabled={!hasFiles || locked || anyBusy}
                onClick={() => generate(t.key)}
                className="flex w-full items-center gap-3 rounded-2xl bg-surface p-4 text-left shadow-sm disabled:cursor-not-allowed disabled:opacity-60"
              >
                <span className={`flex h-10 w-10 shrink-0 items-center justify-center rounded-full ${t.tint}`}>{t.icon}</span>
                <span className="flex-1">
                  <span className="block text-[15px]">{t.title}</span>
                  <span className={`block text-[11px] ${busy ? "text-brand" : "text-muted"}`}>
                    {hasFiles ? (locked && !busy ? "Waiting for processing…" : t.sub) : "Upload papers to unlock the generators."}
                  </span>
                </span>
                <span
                  className={`inline-flex shrink-0 items-center gap-1.5 rounded-full px-3 py-1 text-[11px] ${
                    busy ? "bg-bg text-brand" : "border border-brand/40"
                  }`}
                >
                  {busy && (
                    <span
                      aria-hidden
                      className="inline-block h-3 w-3 animate-spin rounded-full border-2 border-brand border-t-transparent"
                    />
                  )}
                  {busy ? "Generating…" : "Generate"}
                </span>
              </button>
              {busy && <div className="mx-4 -mt-2 h-1 w-1/3 animate-pulse rounded-full bg-brand" />}
            </li>
          );
        })}
      </ul>

      {/* F9: practice set generator configuration */}
      <div className="mt-4 rounded-2xl bg-bg p-4">
        <h3 className="text-[15px]">Practice set</h3>

        <p className="mt-3 text-[11px] text-muted">Number of questions</p>
        <div className="mt-1 flex items-center gap-3">
          <button
            type="button"
            aria-label="Fewer questions"
            disabled={count <= MIN_QUESTIONS}
            onClick={() => setCount((c) => Math.max(MIN_QUESTIONS, c - 1))}
            className="flex h-8 w-8 items-center justify-center rounded-full border border-brand/40 bg-surface disabled:opacity-40"
          >
            -
          </button>
          <span aria-live="polite" className="w-8 text-center text-[17px]">
            {count}
          </span>
          <button
            type="button"
            aria-label="More questions"
            disabled={count >= MAX_QUESTIONS}
            onClick={() => setCount((c) => Math.min(MAX_QUESTIONS, c + 1))}
            className="flex h-8 w-8 items-center justify-center rounded-full border border-brand/40 bg-surface disabled:opacity-40"
          >
            +
          </button>
        </div>

        <p className="mt-4 text-[11px] text-muted">Topics (optional)</p>
        <div className="mt-2 flex flex-wrap gap-2">
          {suggested.map((topic) => (
            <button
              key={topic}
              type="button"
              aria-pressed={selected.has(topic)}
              onClick={() => toggleTopic(topic)}
              className={`rounded-full border px-3 py-1 text-[13px] ${
                selected.has(topic) ? "border-transparent bg-brand text-white" : "border-brand/40 bg-surface"
              }`}
            >
              {topic}
            </button>
          ))}
          {addingTopic ? (
            <input
              aria-label="New topic"
              value={newTopic}
              onChange={(e) => setNewTopic(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === "Enter") addTopic();
                if (e.key === "Escape") setAddingTopic(false);
              }}
              onBlur={addTopic}
              autoFocus
              className="w-28 rounded-full border border-brand/40 bg-surface px-3 py-1 text-[13px]"
            />
          ) : (
            <button
              type="button"
              onClick={() => setAddingTopic(true)}
              className="rounded-full border border-dashed border-brand/60 px-3 py-1 text-[13px] text-brand"
            >
              + Add topic
            </button>
          )}
        </div>

        <button
          type="button"
          disabled={!hasFiles || locked || anyBusy}
          onClick={() => generate("practice-set")}
          className="mt-4 flex w-full items-center justify-center gap-2 rounded-full bg-brand px-4 py-2.5 text-[15px] text-white disabled:cursor-not-allowed disabled:opacity-60"
        >
          {generating["practice-set"] && (
            <span
              aria-hidden
              className="inline-block h-4 w-4 animate-spin rounded-full border-2 border-white border-t-transparent"
            />
          )}
          {generating["practice-set"] ? "Generating…" : `Generate ${count} questions`}
        </button>
      </div>
    </aside>
  );
}
