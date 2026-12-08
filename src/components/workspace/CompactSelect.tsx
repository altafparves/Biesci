"use client";

import { useEffect, useId, useRef, useState } from "react";

export interface CompactSelectOption<T extends string = string> {
  value: T;
  /** Compact label shown inside the trigger button. */
  displayLabel: string;
  /** Full label shown inside the dropdown menu and on hover tooltip. */
  fullLabel: string;
}

export function CompactSelect<T extends string>({
  label,
  options,
  value,
  onChange,
  triggerMaxWidthClass = "max-w-[160px]",
  align = "right",
}: {
  label: string;
  options: CompactSelectOption<T>[];
  value: T;
  onChange: (next: T) => void;
  triggerMaxWidthClass?: string;
  align?: "left" | "right";
}) {
  const [open, setOpen] = useState(false);
  const containerRef = useRef<HTMLDivElement>(null);
  const listboxId = useId();

  const current = options.find((opt) => opt.value === value) ?? options[0];

  useEffect(() => {
    if (!open) return;
    function handlePointerDown(event: MouseEvent) {
      if (!containerRef.current?.contains(event.target as Node)) {
        setOpen(false);
      }
    }
    function handleKeyDown(event: KeyboardEvent) {
      if (event.key === "Escape") setOpen(false);
    }
    document.addEventListener("mousedown", handlePointerDown);
    document.addEventListener("keydown", handleKeyDown);
    return () => {
      document.removeEventListener("mousedown", handlePointerDown);
      document.removeEventListener("keydown", handleKeyDown);
    };
  }, [open]);

  return (
    <div ref={containerRef} className="relative inline-block">
      <button
        type="button"
        aria-haspopup="listbox"
        aria-expanded={open}
        aria-controls={listboxId}
        aria-label={`${label}: ${current?.fullLabel ?? value}`}
        title={current?.fullLabel ?? value}
        onClick={() => setOpen((v) => !v)}
        className="inline-flex cursor-pointer items-center gap-1.5 rounded-full border border-brand/35 bg-surface px-3 py-1.5 text-[12px] text-ink transition hover:border-brand focus-visible:border-brand focus-visible:ring-2 focus-visible:ring-brand/25"
      >
        <span className="shrink-0 text-muted">{label}:</span>
        <span className={`${triggerMaxWidthClass} truncate font-medium text-ink`}>
          {current?.displayLabel ?? value}
        </span>
        <svg
          aria-hidden
          viewBox="0 0 20 20"
          className={`h-3.5 w-3.5 shrink-0 text-brand transition-transform ${open ? "rotate-180" : ""}`}
          fill="none"
          stroke="currentColor"
          strokeWidth="2"
          strokeLinecap="round"
          strokeLinejoin="round"
        >
          <path d="m5 7.5 5 5 5-5" />
        </svg>
      </button>

      {open && (
        <ul
          id={listboxId}
          role="listbox"
          aria-label={label}
          className={`absolute z-30 mt-1.5 max-h-64 min-w-[200px] max-w-[320px] overflow-y-auto rounded-2xl border border-line/70 bg-surface p-1 shadow-lg ${
            align === "right" ? "right-0" : "left-0"
          }`}
        >
          {options.map((opt) => {
            const selected = opt.value === value;
            return (
              <li key={opt.value} role="option" aria-selected={selected}>
                <button
                  type="button"
                  title={opt.fullLabel}
                  onClick={() => {
                    onChange(opt.value);
                    setOpen(false);
                  }}
                  className={`flex w-full cursor-pointer items-start gap-2 rounded-xl px-3 py-2 text-left text-[12px] transition ${
                    selected
                      ? "bg-bg font-medium text-brand-deep"
                      : "text-ink hover:bg-bg/70"
                  }`}
                >
                  <span className="min-w-0 flex-1 leading-snug break-words">{opt.fullLabel}</span>
                  {selected && (
                    <span aria-hidden className="shrink-0 text-brand">
                      ✓
                    </span>
                  )}
                </button>
              </li>
            );
          })}
        </ul>
      )}
    </div>
  );
}
