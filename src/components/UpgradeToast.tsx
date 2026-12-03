"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { UPGRADE_EVENT, type UpgradeInfo } from "@/lib/api";

// Friendly prompt shown whenever the API answers "upgrade_required"; links to /pricing.
export function UpgradeToast() {
  const [info, setInfo] = useState<UpgradeInfo | null>(null);

  useEffect(() => {
    const onUpgrade = (e: Event) => setInfo((e as CustomEvent<UpgradeInfo>).detail);
    window.addEventListener(UPGRADE_EVENT, onUpgrade);
    return () => window.removeEventListener(UPGRADE_EVENT, onUpgrade);
  }, []);

  useEffect(() => {
    if (!info) return;
    const timer = window.setTimeout(() => setInfo(null), 12_000);
    return () => window.clearTimeout(timer);
  }, [info]);

  if (!info) return null;
  return (
    <div
      role="status"
      className="fixed bottom-6 left-1/2 z-50 flex w-[calc(100%-2rem)] max-w-md -translate-x-1/2 items-center gap-4 rounded-2xl bg-night p-4 text-[14px] text-surface shadow-xl"
    >
      <p className="flex-1">{info.message}</p>
      <Link
        href="/pricing"
        onClick={() => setInfo(null)}
        className="whitespace-nowrap rounded-full bg-accent px-4 py-2 text-ink"
      >
        See plans
      </Link>
      <button type="button" aria-label="Dismiss" onClick={() => setInfo(null)} className="text-surface/70">
        ×
      </button>
    </div>
  );
}
