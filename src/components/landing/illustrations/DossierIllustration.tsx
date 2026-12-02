const METRICS = [
  { label: "Derivations", value: 72 },
  { label: "Definitions", value: 24 },
  { label: "Numerical problems", value: 58 },
];

export function DossierIllustration() {
  return (
    <div className="flex flex-col gap-4 rounded-xl border border-line bg-surface p-4 shadow-lg shadow-night/5 md:p-6">
      <div className="flex items-center gap-4">
        <span aria-hidden className="flex h-12 w-12 shrink-0 items-center justify-center rounded-full bg-brand text-base">
          SL
        </span>
        <div>
          <p className="font-serif text-2xl leading-[30px]">Dr. Sample Lecturer</p>
          <p className="text-xs leading-4 text-muted">Signals &amp; Systems · 5 exams analysed</p>
        </div>
      </div>
      {METRICS.map((metric) => (
        <div key={metric.label} className="flex flex-col gap-2 text-sm leading-4">
          <p className="flex justify-between">
            <span>{metric.label}</span>
            <span className="text-muted">{metric.value}%</span>
          </p>
          <span aria-hidden className="h-2 overflow-hidden rounded-full bg-skeleton">
            <span className="block h-full rounded-full bg-brand" style={{ width: `${metric.value}%` }} />
          </span>
        </div>
      ))}
    </div>
  );
}
