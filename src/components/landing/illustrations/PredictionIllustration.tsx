import { Chip } from "../ui/Chip";

const RANKED = [
  { topic: "Fourier Transform", chance: 92 },
  { topic: "Laplace Transform", chance: 81 },
  { topic: "State Space", chance: 67 },
  { topic: "Z-Transform", chance: 54 },
];

export function PredictionIllustration() {
  return (
    <div className="flex flex-col gap-3">
      <div className="flex items-center justify-between gap-3">
        <p className="text-base leading-5">Likely on this exam</p>
        <Chip variant="dark" className="!px-4 !py-2">
          Exam in 6 days
        </Chip>
      </div>
      <ol className="flex flex-col gap-3">
        {RANKED.map((row, i) => (
          <li key={row.topic} className="flex items-center gap-4 rounded-xl border border-line bg-surface px-4 py-3">
            <span className="text-sm text-muted">0{i + 1}</span>
            <span className="flex-1 text-base leading-5">{row.topic}</span>
            <Chip variant={i === 0 ? "accent" : "tint"} className="!px-4 !py-2">
              {row.chance}%
            </Chip>
          </li>
        ))}
      </ol>
    </div>
  );
}
