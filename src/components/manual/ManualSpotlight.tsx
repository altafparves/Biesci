import type { ManualSpotlightData, SpotlightKey } from "@/content/manual";

function SpotlightFallback({ spotlightKey }: { spotlightKey: SpotlightKey }) {
  switch (spotlightKey) {
    case "upload":
      return (
        <div className="flex h-full w-full flex-col justify-between gap-4 p-5 sm:p-6">
          <div className="flex flex-1 flex-col items-center justify-center rounded-2xl border-2 border-dashed border-brand/55 bg-bg/80 px-4 py-6 text-center">
            <span className="flex h-9 w-9 items-center justify-center rounded-full bg-accent text-lg font-medium text-ink">
              +
            </span>
            <p className="mt-2 text-sm font-medium text-ink">Drag &amp; drop exam papers</p>
            <div className="mt-2.5 flex flex-wrap items-center justify-center gap-1.5">
              {["PDF", "JPG", "PNG", "HEIC"].map((ext) => (
                <span
                  key={ext}
                  className="rounded-full border border-brand/30 bg-surface px-2.5 py-0.5 text-[11px] font-medium text-brand-deep"
                >
                  {ext}
                </span>
              ))}
            </div>
          </div>
          <div className="grid grid-cols-3 gap-2">
            {[
              { year: "2025", count: "2 files" },
              { year: "2024", count: "3 files" },
              { year: "2023", count: "2 files" },
            ].map((group, idx) => (
              <div
                key={group.year}
                className={`flex items-center justify-between rounded-xl border px-3 py-2 text-[12px] ${
                  idx === 0 ? "border-brand/40 bg-surface font-medium" : "border-line/80 bg-subtle text-muted"
                }`}
              >
                <span>{group.year}</span>
                <span className="text-[11px]">{group.count}</span>
              </div>
            ))}
          </div>
        </div>
      );

    case "review":
      return (
        <div className="flex h-full w-full items-center justify-center p-5 sm:p-6">
          <div className="w-full max-w-md rounded-2xl border border-warn-bg bg-surface p-4 shadow-sm">
            <div className="flex items-center justify-between text-[11px] text-muted">
              <span>Q3 · Midterm 2024</span>
              <span className="rounded-full bg-warn-bg px-2.5 py-0.5 font-medium text-[#8a6d00]">62% Low</span>
            </div>
            <p className="mt-2 text-[13px] leading-snug text-ink">
              Compare star-schema and snowflake-schema trade-offs for a retail data warehouse.
            </p>
            <div className="mt-3 flex items-center gap-2 rounded-xl bg-warn-bg px-3 py-2 text-[12px] text-[#8a6d00]">
              <span aria-hidden>⚠</span>
              <span>Low confidence tag. Confirm before saving.</span>
            </div>
            <div className="mt-3 flex flex-wrap gap-2">
              <span className="rounded-full bg-brand px-4 py-1.5 text-[12px] font-medium text-white">Confirm tags</span>
              <span className="rounded-full border border-brand/40 bg-surface px-4 py-1.5 text-[12px] text-ink">
                Edit tag
              </span>
            </div>
          </div>
        </div>
      );

    case "context":
      return (
        <div className="flex h-full w-full items-center justify-center p-5 sm:p-6">
          <div className="grid w-full max-w-xl gap-3 sm:grid-cols-[1.2fr_1fr]">
            <div className="rounded-2xl border border-line bg-bg p-4">
              <div className="flex items-center justify-between">
                <p className="text-[13px] font-medium text-ink">Exam context</p>
                <span className="rounded-full bg-success-bg px-2 py-0.5 text-[10px] font-medium text-[#1f7a46]">Saved</span>
              </div>
              <div className="mt-3 space-y-2.5 text-[11px] text-muted">
                <div>
                  <span className="block">Lecturer</span>
                  <div className="mt-1 rounded-lg border border-brand/35 bg-surface px-2.5 py-1.5 text-[12px] text-ink">
                    Dr. Hendra Kusuma
                  </div>
                </div>
                <div>
                  <span className="block">Exam date</span>
                  <div className="mt-1 rounded-lg border border-brand/35 bg-surface px-2.5 py-1.5 text-[12px] text-ink">
                    Dec 18, 2026
                  </div>
                </div>
              </div>
              <div className="mt-3 rounded-full bg-brand px-3 py-1.5 text-center text-[12px] font-medium text-white">
                Save context
              </div>
            </div>
            <div className="flex flex-col justify-between rounded-2xl border border-warn-bg bg-warn-bg/80 p-4">
              <div>
                <p className="text-[10px] uppercase tracking-wide text-[#8a6d00]">Studio shortcut</p>
                <p className="mt-1.5 text-[13px] font-medium text-ink">Which exam are you studying for?</p>
                <p className="mt-1 text-[11px] leading-snug text-muted">
                  Add context once to sharpen predictions and countdown.
                </p>
              </div>
              <div className="mt-3 flex gap-2">
                <span className="rounded-full bg-brand px-3 py-1 text-[11px] text-white">Set context</span>
                <span className="rounded-full border border-brand/30 bg-surface px-3 py-1 text-[11px]">Not now</span>
              </div>
            </div>
          </div>
        </div>
      );

    case "insights":
      return (
        <div className="flex h-full w-full items-center justify-center p-5 sm:p-6">
          <div className="grid w-full grid-cols-1 gap-3 sm:grid-cols-3">
            <div className="rounded-2xl border border-line bg-surface p-3.5 shadow-sm">
              <p className="text-[12px] font-medium text-ink">Topic map</p>
              <p className="text-[10px] text-muted">Questions by year</p>
              <div className="mt-3 grid grid-cols-4 gap-1">
                {[4, 3, 2, 1, 3, 4, 2, 0, 1, 2, 3, 4].map((lvl, idx) => (
                  <span
                    key={idx}
                    className={`h-4 rounded ${
                      lvl === 0
                        ? "border border-dashed border-line"
                        : lvl === 1
                          ? "bg-tint-100"
                          : lvl === 2
                            ? "bg-tint-200"
                            : lvl === 3
                              ? "bg-tint-300"
                              : "bg-brand"
                    }`}
                  />
                ))}
              </div>
            </div>
            <div className="rounded-2xl border border-line bg-surface p-3.5 shadow-sm">
              <p className="text-[12px] font-medium text-ink">Lecturer dossier</p>
              <p className="text-[10px] text-muted">Testing style</p>
              <div className="mt-3 space-y-2">
                {[
                  { label: "Analysis", w: "w-4/5" },
                  { label: "Design", w: "w-3/5" },
                ].map((bar) => (
                  <div key={bar.label}>
                    <span className="text-[10px] text-muted">{bar.label}</span>
                    <div className="mt-1 h-1.5 w-full rounded-full bg-bg">
                      <div className={`h-1.5 rounded-full bg-brand ${bar.w}`} />
                    </div>
                  </div>
                ))}
              </div>
            </div>
            <div className="rounded-2xl border border-line bg-surface p-3.5 shadow-sm">
              <p className="text-[12px] font-medium text-ink">Exam prediction</p>
              <p className="text-[10px] text-muted">Ranked likely topics</p>
              <ol className="mt-3 space-y-1.5 text-[11px] text-ink">
                {["1. Normalization", "2. ETL Pipelines", "3. Indexing"].map((item) => (
                  <li key={item} className="truncate rounded-lg bg-bg px-2 py-1">
                    {item}
                  </li>
                ))}
              </ol>
            </div>
          </div>
        </div>
      );

    case "practice":
      return (
        <div className="flex h-full w-full items-center justify-center p-5 sm:p-6">
          <div className="grid w-full max-w-xl gap-3 sm:grid-cols-[0.85fr_1.15fr]">
            <div className="flex flex-col justify-between rounded-2xl border border-line bg-bg p-4">
              <div>
                <p className="text-[12px] font-medium text-ink">Studio · Practice set</p>
                <p className="mt-2 text-[11px] text-muted">Number of questions: 5</p>
                <div className="mt-2 flex flex-wrap gap-1">
                  {["ETL", "Indexing"].map((t) => (
                    <span key={t} className="rounded-full bg-brand px-2 py-0.5 text-[10px] text-white">
                      {t}
                    </span>
                  ))}
                </div>
              </div>
              <div className="mt-4 rounded-full bg-brand px-3 py-2 text-center text-[12px] font-medium text-white">
                Generate 5 questions
              </div>
            </div>
            <div className="rounded-2xl border border-line bg-surface p-4 shadow-sm">
              <p className="text-[11px] text-muted">Q1 · Practice</p>
              <p className="mt-1 text-[12px] text-ink">Explain when to choose a composite index over a single-column index.</p>
              <div className="mt-3 rounded-xl border border-dashed border-line bg-bg px-3 py-2 text-[11px] text-muted">
                Model answer hidden until you click <strong>Show answer</strong>
              </div>
              <div className="mt-3 flex flex-wrap gap-1.5 text-[10px] font-medium">
                <span className="rounded-full bg-success-bg px-2.5 py-1 text-[#1f7a46]">Understood</span>
                <span className="rounded-full bg-warn-bg px-2.5 py-1 text-[#8a6d00]">Unsure</span>
                <span className="rounded-full bg-danger-bg px-2.5 py-1 text-[#b3392f]">Not Yet</span>
              </div>
            </div>
          </div>
        </div>
      );
  }
}

export function ManualSpotlight({ data }: { data: ManualSpotlightData }) {
  return (
    <figure className="mt-5 max-w-[720px]">
      <div className="relative overflow-hidden rounded-2xl border border-line bg-surface shadow-sm">
        <div className="flex items-center justify-between gap-2 border-b border-line/70 bg-subtle px-4 py-2 text-[11px]">
          <span className="font-medium text-brand-deep">{data.badge}</span>
          <div className="hidden flex-wrap justify-end gap-1.5 sm:flex">
            {data.annotations.map((label) => (
              <span key={label} className="rounded-full border border-line bg-surface px-2 py-0.5 text-[10px] text-muted">
                {label}
              </span>
            ))}
          </div>
        </div>

        {data.src ? (
          <div className="flex w-full items-center justify-center bg-surface p-4">
            {/* eslint-disable-next-line @next/next/no-img-element -- supports drop-in cropped screenshots in /public */}
            <img
              src={data.src}
              alt={data.alt}
              className="max-h-[440px] w-auto max-w-full rounded-xl object-contain"
            />
          </div>
        ) : (
          <div className="aspect-[16/10] w-full bg-page/60" role="img" aria-label={data.alt}>
            <SpotlightFallback spotlightKey={data.key} />
          </div>
        )}
      </div>
      <figcaption className="mt-2 flex flex-wrap items-center justify-between gap-2 text-xs text-muted">
        <span>{data.caption}</span>
        {!data.src && (
          <span className="rounded-full bg-subtle px-2 py-0.5 text-[10px] text-muted print:hidden">
            UI preview placeholder
          </span>
        )}
      </figcaption>
    </figure>
  );
}
