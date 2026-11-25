"use client";

import Link from "next/link";
import { useState } from "react";

// The user avatar with its dropdown (Settings, Log out); used on Home, Workspace and Settings.
export function AccountMenu() {
  const [open, setOpen] = useState(false);

  return (
    <div
      className="relative"
      onBlur={(e) => {
        if (!e.currentTarget.contains(e.relatedTarget)) setOpen(false);
      }}
      onKeyDown={(e) => e.key === "Escape" && setOpen(false)}
    >
      <button
        type="button"
        aria-label="Account menu"
        aria-expanded={open}
        onClick={() => setOpen((v) => !v)}
        className="flex h-11 w-11 items-center justify-center rounded-full bg-line text-sm"
      >
        AP
      </button>
      {open && (
        <ul className="absolute right-0 top-full z-20 mt-2 w-44 rounded-2xl bg-surface p-2 text-[15px] shadow-lg ring-1 ring-line/50">
          <li>
            <Link href="/settings" className="block rounded-xl px-3 py-2 hover:bg-bg">
              Settings
            </Link>
          </li>
          <li>
            <Link href="/login" className="block rounded-xl px-3 py-2 hover:bg-bg">
              Log out
            </Link>
          </li>
        </ul>
      )}
    </div>
  );
}
