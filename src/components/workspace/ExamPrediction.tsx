import type { Workspace } from "@/lib/types";

// UTC keeps the server and browser rendering the same date.
function formatDate(iso: string) {
  return new Date(iso).toLocaleDateString("en-US", { month: "short", day: "numeric", year: "numeric", timeZone: "UTC" });
}

export function ExamPrediction({ ws }: { ws: Workspace }) {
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
        <span className="rounded-full bg-success-bg px-3 py-1 text-[11px] text-[#1f7a46]">Auto updated</span>
      </div>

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
        {predictions.map((p) => (
          <li key={p.rank} className="flex items-start gap-4 rounded-2xl bg-surface p-4 shadow-sm">
            <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-accent text-[15px]">
              {p.rank}
            </span>
            <div className="flex-1">
              <p className="text-[15px]">{p.question}</p>
              <div className="mt-2 flex flex-wrap items-center gap-3">
                <span className="rounded-full bg-bg px-3 py-1 text-[11px] text-brand">{p.topic}</span>
                <span className="text-[11px] text-muted">{p.frequencyLabel}</span>
              </div>
            </div>
          </li>
        ))}
      </ol>

      <button type="button" className="mt-4 rounded-full border border-brand/40 px-4 py-2 text-[13px]">
        View all {total} predictions
      </button>
    </section>
  );
}
