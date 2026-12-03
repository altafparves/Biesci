const RATINGS = [
  { label: "Understood", tone: "bg-rate-good text-rate-good-ink" },
  { label: "Unsure", tone: "bg-rate-mid text-rate-mid-ink" },
  { label: "Not yet", tone: "bg-rate-bad text-rate-bad-ink" },
];

export function PracticeIllustration() {
  return (
    <div className="flex flex-col gap-4 rounded-xl border border-line bg-surface p-4 shadow-lg shadow-night/5 md:p-6">
      <p className="text-[11px] leading-[14px] text-muted">PRACTICE SET · LAPLACE TRANSFORM · 3 OF 8</p>
      <p className="font-serif text-2xl leading-[30px]">Find the inverse Laplace transform of 1 / (s² + 4).</p>
      <ul className="flex flex-wrap gap-2 text-sm leading-4">
        {RATINGS.map((rating) => (
          <li key={rating.label} className={`rounded-full px-4 py-2 ${rating.tone}`}>
            {rating.label}
          </li>
        ))}
      </ul>
    </div>
  );
}
