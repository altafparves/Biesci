"use client";

import { useState } from "react";
import { errorMessage, ratePracticeItem } from "@/lib/api";
import type { PracticeQuestion, SelfReportRating } from "@/lib/types";

const VISIBLE_BY_DEFAULT = 4;

const ratingLabel: Record<SelfReportRating, string> = {
  understood: "Understood",
  unsure: "Unsure",
  not_yet: "Not Yet",
  unrated: "Not rated",
};
const ratingStyle: Record<SelfReportRating, string> = {
  understood: "bg-success-bg text-[#1f7a46]",
  unsure: "bg-warn-bg text-[#8a6d00]",
  not_yet: "bg-danger-bg text-[#b3392f]",
  unrated: "bg-bg text-muted",
};
const RATING_OPTIONS: Exclude<SelfReportRating, "unrated">[] = ["understood", "unsure", "not_yet"];

function toggle(set: Set<string>, id: string) {
  const next = new Set(set);
  if (next.has(id)) next.delete(id);
  else next.add(id);
  return next;
}

function QuestionBody({
  question,
  revealed,
  selectedChoice,
  draftAnswer,
  rating,
  onSelectChoice,
  onChangeDraft,
  onReveal,
  onRate,
}: {
  question: PracticeQuestion;
  revealed: boolean;
  selectedChoice?: string;
  draftAnswer: string;
  rating: SelfReportRating;
  onSelectChoice: (choiceId: string) => void;
  onChangeDraft: (text: string) => void;
  onReveal: () => void;
  onRate: (rating: SelfReportRating) => void;
}) {
  return (
    <div className="space-y-4 border-t border-line/60 px-4 pb-4 pt-3">
      {question.figureLabel && (
        <div className="flex h-28 items-center justify-center rounded-xl border border-dashed border-line bg-bg text-[13px] text-muted">
          {question.figureLabel}
        </div>
      )}

      {question.table && (
        <table className="w-full text-left text-[13px]">
          <thead>
            <tr className="text-muted">
              {question.table.headers.map((h) => (
                <th key={h} className="border-b border-line/60 py-2 pr-3 font-normal">
                  {h}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {question.table.rows.map((row) => (
              <tr key={row.join("|")}>
                {row.map((value, i) => (
                  <td key={i} className="border-b border-line/40 py-2 pr-3">
                    {value}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      )}

      {question.choices && question.choices.length > 0 ? (
        <ul className="space-y-2">
          {question.choices.map((choice) => {
            const selected = selectedChoice === choice.id;
            const correct = revealed && choice.isCorrect;
            return (
              <li key={choice.id}>
                <button
                  type="button"
                  aria-pressed={selected}
                  onClick={() => onSelectChoice(choice.id)}
                  className={`flex w-full items-center gap-3 rounded-xl border px-3 py-2 text-left text-[15px] ${
                    correct
                      ? "border-[#1f7a46] bg-success-bg"
                      : selected
                        ? "border-brand bg-bg"
                        : "border-line/60 bg-surface"
                  }`}
                >
                  <span className="flex h-6 w-6 items-center justify-center rounded-full bg-bg text-[11px]">
                    {choice.id}
                  </span>
                  <span className="flex-1">{choice.text}</span>
                  {correct && <span className="text-[11px] text-[#1f7a46]">Correct</span>}
                </button>
              </li>
            );
          })}
        </ul>
      ) : (
        <label className="block">
          <span className="text-[11px] text-muted">Your answer</span>
          <textarea
            rows={4}
            value={draftAnswer}
            onChange={(e) => onChangeDraft(e.target.value)}
            placeholder="Write your answer or solution steps before revealing the model answer…"
            className="mt-1 block w-full rounded-xl border border-brand/30 bg-bg px-3.5 py-2.5 text-[14px] text-ink placeholder:text-muted/70 focus:border-brand focus:outline-none"
          />
        </label>
      )}

      {revealed ? (
        <>
          <div className="rounded-xl bg-bg p-4">
            <p className="text-[11px] text-muted">Model answer</p>
            <p className="mt-1 text-[15px]">{question.modelAnswer}</p>
          </div>
          <div>
            <p className="text-[13px] text-muted">How well do you know this?</p>
            <div className="mt-2 flex flex-wrap gap-2">
              {RATING_OPTIONS.map((option) => (
                <button
                  key={option}
                  type="button"
                  aria-pressed={rating === option}
                  onClick={() => onRate(option)}
                  className={`rounded-full border px-4 py-1.5 text-[13px] ${
                    rating === option ? `${ratingStyle[option]} border-transparent` : "border-brand/40"
                  }`}
                >
                  {ratingLabel[option]}
                </button>
              ))}
            </div>
          </div>
        </>
      ) : (
        <div>
          <button type="button" onClick={onReveal} className="rounded-full bg-brand px-5 py-2 text-[13px] text-white">
            Show answer
          </button>
          <p className="mt-2 text-[11px] text-muted">The model answer stays hidden until you reveal it.</p>
        </div>
      )}
    </div>
  );
}

export function PracticeSet({
  questions,
  workspaceId,
}: {
  questions: PracticeQuestion[];
  workspaceId?: string;
}) {
  const [ratings, setRatings] = useState<Record<string, SelfReportRating>>(() =>
    Object.fromEntries(questions.map((q) => [q.id, q.rating])),
  );
  const [expanded, setExpanded] = useState<Set<string>>(new Set());
  const [revealed, setRevealed] = useState<Set<string>>(new Set());
  const [choices, setChoices] = useState<Record<string, string>>({});
  const [drafts, setDrafts] = useState<Record<string, string>>({});
  const [showAll, setShowAll] = useState(false);
  const [collapsed, setCollapsed] = useState(false);
  const [error, setError] = useState<string | null>(null);

  if (questions.length === 0) return null;

  const ratedCount = questions.filter((q) => (ratings[q.id] ?? q.rating) !== "unrated").length;
  const visible = showAll ? questions : questions.slice(0, VISIBLE_BY_DEFAULT);

  return (
    <section className="rounded-[28px] bg-surface p-6 shadow-sm">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <h2 className="text-[22px]">Practice set</h2>
          <p className="text-[11px] text-muted">
            {questions.length} questions · {ratedCount} rated
          </p>
        </div>
        <div className="flex items-center gap-2">
          <span className="rounded-full bg-bg px-3 py-1 text-[11px] text-muted">Generated today</span>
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
          {error && (
        <p role="alert" className="mt-3 text-[13px] text-[#b3392f]">
          {error}
        </p>
      )}

      <ul className="mt-5 space-y-3">
        {visible.map((q) => {
          const isOpen = expanded.has(q.id);
          const rating = ratings[q.id] ?? q.rating;
          return (
            <li key={q.id} className="rounded-2xl bg-surface shadow-sm ring-1 ring-line/40">
              <button
                type="button"
                aria-expanded={isOpen}
                onClick={() => setExpanded((current) => toggle(current, q.id))}
                className="flex w-full items-center gap-3 px-4 py-3 text-left"
              >
                <span className="w-8 shrink-0 text-[13px] text-muted">{q.numberLabel}</span>
                <span className="flex-1 text-[15px]">{q.prompt}</span>
                <span className="hidden shrink-0 rounded-full bg-bg px-3 py-1 text-[11px] text-brand sm:inline">
                  {q.topic}
                </span>
                <span className={`shrink-0 whitespace-nowrap rounded-full px-3 py-1 text-[11px] ${ratingStyle[rating]}`}>
                  {ratingLabel[rating]}
                </span>
                <span className="text-xs">{isOpen ? "⌃" : "⌄"}</span>
              </button>
              {isOpen && (
                <QuestionBody
                  question={q}
                  revealed={revealed.has(q.id)}
                  selectedChoice={choices[q.id]}
                  draftAnswer={drafts[q.id] ?? ""}
                  rating={rating}
                  onSelectChoice={(choiceId) => setChoices((current) => ({ ...current, [q.id]: choiceId }))}
                  onChangeDraft={(text) => setDrafts((current) => ({ ...current, [q.id]: text }))}
                  onReveal={() => setRevealed((current) => new Set(current).add(q.id))}
                  onRate={(next) => {
                    setRatings((current) => ({ ...current, [q.id]: next }));
                    if (workspaceId) {
                      ratePracticeItem(workspaceId, q.id, next).catch((cause) =>
                        setError(`Your rating was not saved. ${errorMessage(cause)}`),
                      );
                      setError(null);
                    }
                  }}
                />
              )}
            </li>
          );
        })}
      </ul>

      {questions.length > VISIBLE_BY_DEFAULT && (
        <button
          type="button"
          onClick={() => setShowAll((v) => !v)}
          className="mt-4 rounded-full border border-brand/40 px-4 py-2 text-[13px]"
        >
          {showAll ? "Show fewer questions" : `Show all ${questions.length} questions`}
        </button>
      )}
        </>
      )}
    </section>
  );
}
