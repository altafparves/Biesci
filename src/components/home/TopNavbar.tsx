"use client";

import Link from "next/link";
import { useState } from "react";
import { GlobalSearch } from "./GlobalSearch";

// Biesci mark: a stack of exam papers.
function Logo() {
  return (
    <svg width="32" height="32" viewBox="0 0 32 32" fill="none" aria-hidden>
      <rect x="4" y="3" width="20" height="24" rx="4" fill="#019acd" />
      <rect x="9" y="7" width="20" height="22" rx="4" fill="#ffcd2a" />
      <path d="M14 15h10M14 20h7" stroke="#141414" strokeWidth="2" strokeLinecap="round" />
    </svg>
  );
}

export function TopNavbar() {
  const [menuOpen, setMenuOpen] = useState(false);

  return (
    <header className="flex items-center gap-6 px-8 py-5">
      <Link href="/" className="flex items-center gap-2">
        <Logo />
        <span className="font-serif text-[26px]">Biesci</span>
      </Link>

      <div className="flex flex-1 justify-center">
        <GlobalSearch />
      </div>

      <div
        className="relative"
        onBlur={(e) => {
          if (!e.currentTarget.contains(e.relatedTarget)) setMenuOpen(false);
        }}
        onKeyDown={(e) => e.key === "Escape" && setMenuOpen(false)}
      >
        <button
          type="button"
          aria-label="Account menu"
          aria-expanded={menuOpen}
          onClick={() => setMenuOpen((v) => !v)}
          className="flex h-11 w-11 items-center justify-center rounded-full bg-line text-sm"
        >
          AP
        </button>
        {menuOpen && (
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
    </header>
  );
}
