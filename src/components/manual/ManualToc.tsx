"use client";

import { useEffect, useState } from "react";
import type { ManualStep } from "@/content/manual";

const EXTRA_SECTIONS = [{ id: "faq", label: "FAQ & Troubleshooting" }];

export function ManualToc({ steps }: { steps: ManualStep[] }) {
  const [activeId, setActiveId] = useState<string>(steps[0]?.id ?? "");
  const [mobileOpen, setMobileOpen] = useState(false);

  useEffect(() => {
    const ids = [...steps.map((s) => s.id), ...EXTRA_SECTIONS.map((s) => s.id)];
    const elements = ids
      .map((id) => document.getElementById(id))
      .filter((el): el is HTMLElement => el !== null);

    if (elements.length === 0) return;

    const observer = new IntersectionObserver(
      (entries) => {
        const visible = entries
          .filter((entry) => entry.isIntersecting)
          .sort((a, b) => a.boundingClientRect.top - b.boundingClientRect.top);
        if (visible[0]?.target.id) {
          setActiveId(visible[0].target.id);
        }
      },
      { rootMargin: "-15% 0px -65% 0px", threshold: 0 },
    );

    elements.forEach((el) => observer.observe(el));
    return () => observer.disconnect();
  }, [steps]);

  const list = (onNavigate?: () => void) => (
    <ol className="space-y-1 list-none">
      {steps.map((step, i) => {
        const isActive = activeId === step.id;
        return (
          <li key={step.id}>
            <a
              href={`#${step.id}`}
              aria-current={isActive ? "location" : undefined}
              onClick={onNavigate}
              className={`flex items-start gap-2.5 rounded-xl px-3 py-2 text-[13px] leading-snug transition ${
                isActive
                  ? "bg-warn-bg font-medium text-ink"
                  : "text-muted hover:bg-subtle hover:text-ink"
              }`}
            >
              <span
                className={`mt-0.5 flex h-5 w-5 shrink-0 items-center justify-center rounded-full text-[11px] tabular-nums ${
                  isActive ? "bg-brand text-white" : "bg-bg text-brand-deep"
                }`}
              >
                {i + 1}
              </span>
              <span>{step.title}</span>
            </a>
          </li>
        );
      })}
      <li className="pt-2 mt-2 border-t border-line/70">
        {EXTRA_SECTIONS.map((item) => {
          const isActive = activeId === item.id;
          return (
            <a
              key={item.id}
              href={`#${item.id}`}
              aria-current={isActive ? "location" : undefined}
              onClick={onNavigate}
              className={`flex items-center gap-2.5 rounded-xl px-3 py-2 text-[13px] leading-snug transition ${
                isActive
                  ? "bg-warn-bg font-medium text-ink"
                  : "text-muted hover:bg-subtle hover:text-ink"
              }`}
            >
              <span
                className={`flex h-5 w-5 shrink-0 items-center justify-center rounded-full text-[11px] ${
                  isActive ? "bg-brand text-white" : "bg-bg text-brand-deep"
                }`}
              >
                ?
              </span>
              <span>{item.label}</span>
            </a>
          );
        })}
      </li>
    </ol>
  );

  return (
    <>
      {/* Mobile collapsible contents */}
      <nav aria-label="Manual contents" className="rounded-2xl border border-line bg-surface lg:hidden print:hidden">
        <button
          type="button"
          aria-expanded={mobileOpen}
          onClick={() => setMobileOpen((v) => !v)}
          className="flex w-full items-center justify-between px-4 py-3 text-left"
        >
          <span className="font-serif text-lg">Contents</span>
          <span className="rounded-full bg-bg px-2.5 py-0.5 text-[11px] text-muted">
            {mobileOpen ? "Hide ⌃" : `${steps.length} steps ⌄`}
          </span>
        </button>
        {mobileOpen && <div className="border-t border-line/70 p-3">{list(() => setMobileOpen(false))}</div>}
      </nav>

      {/* Desktop sticky sidebar */}
      <aside className="hidden lg:block print:hidden">
        <nav
          aria-label="Manual contents"
          className="sticky top-6 max-h-[calc(100vh-3rem)] overflow-y-auto rounded-2xl border border-line bg-surface p-4 shadow-sm"
        >
          <p className="px-3 pb-2 text-[11px] font-medium uppercase tracking-wider text-muted">Contents</p>
          {list()}
        </nav>
      </aside>
    </>
  );
}
