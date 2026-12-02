const YEARS = [2020, 2021, 2022, 2023, 2024, 2025];

// Heat levels, cold to hot.
const LEVELS = ["bg-subtle ring-1 ring-tint-100", "bg-tint-100", "bg-tint-200", "bg-tint-300", "bg-brand", "bg-accent"];

const ROWS: { topic: string; levels: number[] }[] = [
  { topic: "Fourier Transform", levels: [2, 3, 3, 4, 4, 5] },
  { topic: "Laplace Transform", levels: [1, 2, 2, 3, 3, 4] },
  { topic: "State Space", levels: [0, 1, 2, 2, 3, 3] },
  { topic: "Z-Transform", levels: [1, 1, 2, 2, 2, 3] },
  { topic: "Convolution", levels: [2, 2, 1, 1, 2, 1] },
];

const GRID = "grid grid-cols-[88px_repeat(6,minmax(0,40px))] items-center gap-1.5 md:grid-cols-[132px_repeat(6,40px)]";

export function HeatmapIllustration() {
  return (
    <div role="img" aria-label="Sample topic heatmap: five topics across the years 2020 to 2025" className="flex flex-col gap-3 text-[11px] leading-[14px]">
      <div aria-hidden className={`${GRID} text-muted`}>
        <span />
        {YEARS.map((year) => (
          <span key={year} className="text-center">
            {year}
          </span>
        ))}
      </div>
      {ROWS.map((row) => (
        <div aria-hidden key={row.topic} className={GRID}>
          <span className="truncate">{row.topic}</span>
          {row.levels.map((level, i) => (
            <span key={YEARS[i]} className={`h-8 rounded-lg ${LEVELS[level]}`} />
          ))}
        </div>
      ))}
    </div>
  );
}
