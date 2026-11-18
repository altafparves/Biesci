import type { Workspace } from "@/lib/types";

const cell: Record<number, string> = {
  0: "border border-dashed border-line text-line",
  1: "bg-[#d0eef9] text-ink",
  2: "bg-[#a6dcf0] text-ink",
  3: "bg-[#6dc8e6] text-ink",
  4: "bg-brand text-white",
};

export function TopicMap({ ws }: { ws: Workspace }) {
  return (
    <section className="rounded-[28px] bg-surface p-6 shadow-sm">
      <div className="flex items-start justify-between gap-4">
        <div>
          <h2 className="text-[22px]">Topic map</h2>
          <p className="text-[11px] text-muted">Questions per topic, by year</p>
        </div>
        <div className="flex gap-2 text-[13px]">
          <button className="rounded-full border border-brand/40 px-4 py-2">Exam type: Final ⌄</button>
          <button className="rounded-full border border-brand/40 px-4 py-2">Lecturer: All ⌄</button>
        </div>
      </div>

      <div
        className="mt-6 grid items-center gap-x-2 gap-y-2"
        style={{ gridTemplateColumns: `200px repeat(${ws.years.length}, 1fr)` }}
      >
        <div />
        {ws.years.map((y) => (
          <div key={y} className="text-center text-sm text-muted">
            {y}
          </div>
        ))}
        {ws.topicMap.map((row) => {
          const never = Object.values(row.counts).every((c) => c === 0);
          return (
            <div key={row.topic} className="contents">
              <div className={`flex items-center gap-2 text-[15px] ${never ? "text-brand/60" : ""}`}>
                {row.appearsEveryYear && <span className="h-2 w-2 rounded-full bg-accent" />}
                {row.topic}
              </div>
              {ws.years.map((y) => {
                const n = row.counts[y] ?? 0;
                return (
                  <div
                    key={y}
                    className={`flex h-9 items-center justify-center rounded-lg text-sm ${cell[Math.min(n, 4)]}`}
                  >
                    {n}
                  </div>
                );
              })}
            </div>
          );
        })}
      </div>

      <div className="mt-5 flex items-center gap-4 text-[11px] text-muted">
        <span className="flex items-center gap-1.5">
          <span className="h-2 w-2 rounded-full bg-accent" /> Appears every year
        </span>
        <span className="flex items-center gap-1.5">
          Fewer
          {[0, 1, 2, 3, 4].map((n) => (
            <span key={n} className={`inline-block h-3.5 w-3.5 rounded-full ${n === 0 ? "border border-brand/40" : cell[n].split(" ")[0]}`} />
          ))}
          More
        </span>
        <span>Faded row: never appears</span>
      </div>
    </section>
  );
}
