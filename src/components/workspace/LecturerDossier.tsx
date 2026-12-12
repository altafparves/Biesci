"use client";

import { useMemo, useState } from "react";
import { formatLecturerDisplay } from "@/lib/formatLecturer";
import type { LecturerDossier as Dossier } from "@/lib/types";
import { CompactSelect, type CompactSelectOption } from "./CompactSelect";

export function LecturerDossier({ dossiers }: { dossiers: Dossier[] }) {
  const [selected, setSelected] = useState(0);
  const [collapsed, setCollapsed] = useState(false);
  const dossier = dossiers[selected];

  const options = useMemo<CompactSelectOption[]>(
    () =>
      dossiers.map((d, i) => ({
        value: String(i),
        displayLabel: formatLecturerDisplay(d.lecturer),
        fullLabel: d.lecturer,
      })),
    [dossiers],
  );

  if (!dossier) return null;

  const shortName = formatLecturerDisplay(dossier.lecturer);

  return (
    <section className="rounded-[28px] bg-surface p-6 shadow-sm">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div className="min-w-0">
          <h2 className="text-[22px] leading-tight">Lecturer dossier</h2>
          <p className="mt-0.5 text-[11px] text-muted">Testing style detected from your papers</p>
        </div>
        <div className="flex flex-wrap items-center justify-end gap-2">
          {!collapsed && dossiers.length > 1 && (
            <CompactSelect
              label="Lecturer"
              options={options}
              value={String(selected)}
              onChange={(next) => setSelected(Number(next))}
              triggerMaxWidthClass="max-w-[160px]"
            />
          )}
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
        <div className="mt-5 grid gap-5 md:grid-cols-3">
        <div className="min-w-0">
          <p title={dossier.lecturer} className="truncate text-[15px] font-medium">
            {shortName}
          </p>
          <p className="mt-1 text-[11px] text-muted">{dossier.yearsDetectedLabel}</p>
          <p className="mt-4 text-[11px] text-muted">Average question length</p>
          <p className="mt-1 font-serif text-[36px] leading-none">{dossier.avgWordCount} words</p>
        </div>

        <div className="min-w-0">
          <h3 className="text-[12px] text-muted">Question types</h3>
          <ul className="mt-2 space-y-2.5">
            {dossier.questionTypes.map((t) => (
              <li key={t.type}>
                <div className="flex items-center justify-between gap-2 text-[13px]">
                  <span className="truncate">{t.type}</span>
                  <span className="shrink-0 tabular-nums">{t.percentage}%</span>
                </div>
                <div className="mt-1 h-2 rounded-full bg-bg">
                  <div className="h-2 rounded-full bg-brand" style={{ width: `${t.percentage}%` }} />
                </div>
              </li>
            ))}
          </ul>
        </div>

        <div className="min-w-0">
          <h3 className="text-[12px] text-muted">Top 3 topics</h3>
          <ol className="mt-2 space-y-1 text-[14px]">
            {dossier.topTopics.slice(0, 3).map((topic, i) => (
              <li key={topic} title={topic} className="truncate">
                {i + 1}. {topic}
              </li>
            ))}
          </ol>
          {dossier.signatureTopics.length > 0 && (
            <>
              <h3 className="mt-4 text-[12px] text-muted">Signature topics</h3>
              <div className="mt-2 flex flex-wrap gap-1.5">
                {dossier.signatureTopics.map((topic) => (
                  <span
                    key={topic}
                    title={topic}
                    className="max-w-full truncate rounded-full bg-warn-bg px-2.5 py-1 text-[11px]"
                  >
                    {topic}
                  </span>
                ))}
              </div>
            </>
          )}
        </div>
      </div>
      )}
    </section>
  );
}
