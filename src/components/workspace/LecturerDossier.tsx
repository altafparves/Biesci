"use client";

import { useState } from "react";
import type { LecturerDossier as Dossier } from "@/lib/types";

export function LecturerDossier({ dossiers }: { dossiers: Dossier[] }) {
  const [selected, setSelected] = useState(0);
  const dossier = dossiers[selected];
  if (!dossier) return null;

  return (
    <section className="rounded-[28px] bg-surface p-6 shadow-sm">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <h2 className="text-[22px]">Lecturer dossier</h2>
          <p className="text-[11px] text-muted">Testing style detected from your papers</p>
        </div>
        <div role="group" aria-label="Lecturer" className="flex rounded-full border border-brand/40 p-0.5 text-[13px]">
          {dossiers.map((d, i) => (
            <button
              key={d.lecturer}
              type="button"
              aria-pressed={i === selected}
              onClick={() => setSelected(i)}
              className={`rounded-full px-3 py-1.5 ${i === selected ? "bg-brand text-white" : "text-ink"}`}
            >
              {d.lecturer}
            </button>
          ))}
        </div>
      </div>

      <div className="mt-6 grid gap-6 md:grid-cols-3">
        <div>
          <p className="text-[15px]">{dossier.lecturer}</p>
          <p className="mt-1 text-[11px] text-muted">{dossier.yearsDetectedLabel}</p>
          <p className="mt-5 text-[11px] text-muted">Average question length</p>
          <p className="font-serif text-[40px] leading-none">{dossier.avgWordCount} words</p>
        </div>

        <div>
          <h3 className="text-[13px] text-muted">Question types</h3>
          <ul className="mt-2 space-y-3">
            {dossier.questionTypes.map((t) => (
              <li key={t.type}>
                <div className="flex justify-between text-[13px]">
                  <span>{t.type}</span>
                  <span>{t.percentage}%</span>
                </div>
                <div className="mt-1 h-2 rounded-full bg-bg">
                  <div className="h-2 rounded-full bg-brand" style={{ width: `${t.percentage}%` }} />
                </div>
              </li>
            ))}
          </ul>
        </div>

        <div>
          <h3 className="text-[13px] text-muted">Top 3 topics</h3>
          <ol className="mt-2 space-y-1 text-[15px]">
            {dossier.topTopics.slice(0, 3).map((topic, i) => (
              <li key={topic}>
                {i + 1}. {topic}
              </li>
            ))}
          </ol>
          <h3 className="mt-4 text-[13px] text-muted">Signature topics</h3>
          <div className="mt-2 flex flex-wrap gap-2">
            {dossier.signatureTopics.map((topic) => (
              <span key={topic} className="rounded-full bg-warn-bg px-3 py-1 text-[11px]">
                {topic}
              </span>
            ))}
          </div>
        </div>
      </div>
    </section>
  );
}
