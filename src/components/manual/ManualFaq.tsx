"use client";

import Link from "next/link";
import { useState } from "react";
import type { ManualFaqItem } from "@/content/manual";

export function ManualFaq({ items }: { items: ManualFaqItem[] }) {
  const [openId, setOpenId] = useState<string | null>(items[0]?.id ?? null);

  return (
    <div className="space-y-3">
      {items.map((item) => {
        const isOpen = openId === item.id;
        return (
          <div key={item.id} className="rounded-2xl border border-line bg-surface shadow-sm">
            <button
              type="button"
              aria-expanded={isOpen}
              onClick={() => setOpenId(isOpen ? null : item.id)}
              className="flex w-full cursor-pointer items-center justify-between gap-4 px-5 py-4 text-left"
            >
              <span className="font-medium text-ink">{item.question}</span>
              <span
                aria-hidden
                className={`shrink-0 text-sm text-brand-deep transition-transform ${isOpen ? "rotate-180" : ""}`}
              >
                ⌄
              </span>
            </button>
            {isOpen && (
              <div className="border-t border-line/60 px-5 pb-4 pt-3 text-sm leading-6 text-muted">
                <p>{item.answer}</p>
                {item.link && (
                  <p className="mt-2">
                    <Link href={item.link.href} className="font-medium text-brand-deep underline hover:text-ink">
                      {item.link.label} →
                    </Link>
                  </p>
                )}
              </div>
            )}
          </div>
        );
      })}
    </div>
  );
}
